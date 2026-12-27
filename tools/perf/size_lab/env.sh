# the paths a build and the scripts here need (source it)
export PYTHON="${PYTHON:-$HOME/.pyenv/versions/3.11.5/bin/python}" UPKR="${UPKR:-$HOME/.cargo/bin/upkr}"
export AC79_SDK="${AC79_SDK:-$HOME/side/fm1-loom-controller/base/.toolchain/ac79-sdk}" PATH="$(dirname "$PYTHON"):$PATH"
