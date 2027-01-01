// SPDX-License-Identifier: MPL-2.0
// A stand-in FM-1 and APC Key 25 mk2 for the app in the iOS Simulator, or in a browser on this Mac (standin.sh): two sets of made-up MIDI ports. Behind the
// FM-1's is the firmware itself, the simulator of ./build.sh --host, which runs on the Mac and is joined by pipes in DIR: host.in
// is its script, sx.pipe what it sends. DIR/ctl.pipe takes commands, a line each:
//   key NOTE VEL (0: up) | pad NOTE | padup NOTE | cc N VALUE | leds | unplug | plug | quit
// and what goes by is printed. Nothing of it makes a sound.
import CoreMIDI
import Foundation

let args = CommandLine.arguments
setvbuf(stdout, nil, _IOLBF, 0)
let t0 = Date()
func say(_ s: String) { print(String(format: "%7.2f ", Date().timeIntervalSince(t0)) + s) }
func hex<S: Sequence>(_ b: S) -> String where S.Element == UInt8 { b.map { String(format: "%02X", $0) }.joined() }

let queue = DispatchQueue(label: "standin")
var client = MIDIClientRef()
MIDIClientCreateWithBlock("standin" as CFString, &client, nil)
func source(_ name: String) -> MIDIEndpointRef { var e = MIDIEndpointRef(); let st = MIDISourceCreate(client, name as CFString, &e); if st != 0 { say("no source: \(st)") }; return e }
func destination(_ name: String, _ heard: @escaping ([UInt8]) -> Void) -> MIDIEndpointRef {
    var e = MIDIEndpointRef()
    MIDIDestinationCreateWithBlock(client, name as CFString, &e) { list, _ in
        var bytes = [UInt8]()
        for p in list.unsafeSequence() { bytes += Array(UnsafeRawBufferPointer(start: UnsafeRawPointer(p) + MemoryLayout<MIDIPacket>.offset(of: \.data)!, count: Int(p.pointee.length))) }
        queue.async { heard(bytes) }
    }
    return e
}
func send(_ from: MIDIEndpointRef, _ bytes: [UInt8]) {
    let room = bytes.count + 64
    let list = UnsafeMutableRawPointer.allocate(byteCount: room, alignment: 4).bindMemory(to: MIDIPacketList.self, capacity: 1)
    let first = MIDIPacketListInit(list)
    _ = MIDIPacketListAdd(list, room, first, 0, bytes.count, bytes)
    MIDIReceived(from, list)
    list.deallocate()
}

// --- the firmware
let pipePath = args[1] + "/sx.pipe"
let pipeFd = open(pipePath, O_RDWR | O_NONBLOCK), hostFd = open(args[1] + "/host.in", O_RDWR)
let ctlFd = open(args[1] + "/ctl.pipe", O_RDWR)
var fm1Out = MIDIEndpointRef(), sentToApp = 0, got = [Int: Int]()
func tell(_ s: String) { let b = Array((s + "\n").utf8); _ = write(hostFd, b, b.count) }
var frame = [UInt8]()
let reader = DispatchSource.makeReadSource(fileDescriptor: pipeFd, queue: queue)
reader.setEventHandler {
    var buf = [UInt8](repeating: 0, count: 65536)
    let n = read(pipeFd, &buf, buf.count)
    for b in buf.prefix(max(n, 0)) {
        if b == 0xF0 { frame = [] }
        frame.append(b)
        if b == 0xF7 { send(fm1Out, frame); sentToApp += 1; got[Int(frame.count > 5 ? frame[5] : 0), default: 0] += 1; frame = [] }
    }
}
reader.resume()
tell("sysex_log \(pipePath)")
var sx = [UInt8](), inSx = false, short = [UInt8](), cmds = [Int: Int]()
func fm1Heard(_ bytes: [UInt8]) {
    for b in bytes where b < 0xF8 {
        if b == 0xF0 { inSx = true; sx = [b] } else if inSx {
            sx.append(b)
            if b == 0xF7 { inSx = false; tell("sysex " + sx.map { String(format: "%02X", $0) }.joined(separator: " ")); if sx.count > 5 { let c = Int(sx[5]); cmds[c, default: 0] += 1; if c != 0x01 || cmds[c]! < 5 { say("app -> fm1 lcp \(String(format: "%02X", c)) \(hex(sx.dropFirst(6).dropLast()))") } } }
        } else {
            if b & 0x80 != 0 { short = [b] } else { short.append(b) }
            let need = (0xC0...0xDF).contains(short[0]) ? 2 : 3
            if short.count == need {
                let p = short + (need == 2 ? [0] : [])
                say("app -> fm1 midi \(hex(short))")
                tell(String(format: "midi %02X %02X %02X", p[0], p[1], p[2])); short = [short[0]]
            }
        }
    }
}
// --- the APC: Keys, then Control, as the real one has them
var keysOut = MIDIEndpointRef(), controlOut = MIDIEndpointRef()
var leds = [Int: (Int, Int)](), ledCount = 0
func controlHeard(_ b: [UInt8]) {
    var i = 0
    while i + 2 < b.count { if b[i] & 0xF0 == 0x90 { leds[Int(b[i + 1])] = (Int(b[i] & 15), Int(b[i + 2])); ledCount += 1 }; i += 3 }
}
// --- the cables, both at once
var ports = [MIDIEndpointRef]()
func plug() {
    if !ports.isEmpty { return }
    fm1Out = source("SPOOL-8 FM-1"); keysOut = source("APC Key 25 mk2"); controlOut = source("APC Key 25 mk2")
    ports = [fm1Out, keysOut, controlOut, destination("SPOOL-8 FM-1", fm1Heard),
             destination("APC Key 25 mk2") { say("app -> apc KEYS \(hex($0))") }, destination("APC Key 25 mk2", controlHeard)]
}
func unplug() { ports.forEach { MIDIEndpointDispose($0) }; ports = [] }
plug()
let timer = DispatchSource.makeTimerSource(queue: queue)
timer.schedule(deadline: .now(), repeating: .milliseconds(10))
timer.setEventHandler { tell("wait 10\nsysex_log \(pipePath)") }
timer.resume()
say("ready")
dup2(ctlFd, 0)
while let line = readLine() {
    let w = line.split(separator: " ").map(String.init), n = w.dropFirst().compactMap { UInt8($0) }
    queue.sync {
        switch w.first {
        case "unplug": unplug(); say("unplugged")
        case "plug": plug(); say("plugged in")
        case "key": send(keysOut, [n[1] > 0 ? 0x90 : 0x80, n[0], n[1]])
        case "pad": send(controlOut, [0x90, n[0], 0x7F])
        case "padup": send(controlOut, [0x80, n[0], 0])
        case "cc": send(controlOut, [0xB0, n[0], n[1]])
        case "leds":
            let lit = leds.filter { $0.value.1 != 0 }.sorted { $0.key < $1.key }.map { "\($0.key):\($0.value.1)" }
            say("leds: \(lit.count) lit of \(leds.count) set, \(ledCount) messages: \(lit.joined(separator: " "))")
            say("fm1 -> app: \(sentToApp) messages \(got.sorted { $0.key < $1.key }.map { String(format: "%02X:%d", $0.key, $0.value) }.joined(separator: " ")); app -> fm1 commands: " + cmds.sorted { $0.key < $1.key }.map { String(format: "%02X:%d", $0.key, $0.value) }.joined(separator: " "))
        default: break
        }
    }
    if w.first == "quit" { break }
}
MIDIClientDispose(client)
