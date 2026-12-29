import LoomShared
import UIKit

/// The app is `LoomIosApp`, in ../shared: one session for as long as this runs.
@main
final class AppDelegate: UIResponder, UIApplicationDelegate {
    let loom = LoomIosApp()

    func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?
    ) -> Bool {
        loom.start()
        return true
    }
}

final class SceneDelegate: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?

    private var loom: LoomIosApp? { (UIApplication.shared.delegate as? AppDelegate)?.loom }

    func scene(_ scene: UIScene, willConnectTo session: UISceneSession, options: UIScene.ConnectionOptions) {
        guard let scene = scene as? UIWindowScene, let loom else { return }
        let window = UIWindow(windowScene: scene)
        window.backgroundColor = .black
        window.rootViewController = FullScreenController(showing: loom.viewController())
        window.makeKeyAndVisible()
        self.window = window
    }

    func sceneDidBecomeActive(_ scene: UIScene) { loom?.didBecomeActive() }

    func sceneDidEnterBackground(_ scene: UIScene) { loom?.didEnterBackground() }
}

/// The whole screen for the app: no status bar, no line at the bottom, and a swipe from an edge goes to the app first.
final class FullScreenController: UIViewController {
    private let content: UIViewController

    init(showing content: UIViewController) {
        self.content = content
        super.init(nibName: nil, bundle: nil)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) { fatalError("made in code only") }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .black
        addChild(content)
        content.view.frame = view.bounds
        content.view.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        view.addSubview(content.view)
        content.didMove(toParent: self)
    }

    override var prefersStatusBarHidden: Bool { true }
    override var prefersHomeIndicatorAutoHidden: Bool { true }
    override var preferredScreenEdgesDeferringSystemGestures: UIRectEdge { [.bottom, .top] }
    override var supportedInterfaceOrientations: UIInterfaceOrientationMask {
        traitCollection.userInterfaceIdiom == .pad ? .all : .landscape
    }
}
