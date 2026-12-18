set -x
export TMPDIR=/hive/protomega/runtimes/tmp UV_CACHE_DIR=/hive/protomega/runtimes/uvcache UV_PYTHON_INSTALL_DIR=/hive/protomega/runtimes/uvpython
UV=/hive/protomega/runtimes/tools/uvenv/bin/uv
tar -xzf /hive/protomega/runtimes/goalchainer-v2-pymetta-native.2/dl/pymetta-native2-linux-x86_64.tar.gz -C /hive/protomega/runtimes/goalchainer-v2-pymetta-native.2/wheels; echo TAR_RC=$?; ls /hive/protomega/runtimes/goalchainer-v2-pymetta-native.2/wheels
cd /hive/protomega/runtimes/goalchainer-v2-pymetta-native.2/src && GOALCHAINER_NATIVE_WHEELS=/hive/protomega/runtimes/goalchainer-v2-pymetta-native.2/wheels $UV run --python 3.13 --no-project scripts/native-wheels.py place; echo PLACE_RC=$?
$UV sync --frozen --python 3.13 --extra dev; echo SYNC_RC=$?
.venv/bin/python scripts/native-wheels.py check; echo CHECK_RC=$?
