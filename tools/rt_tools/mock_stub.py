"""Run drive_controller's mock with StubSensors (as run200a, pre sensor-replay): block .sensors import -> make_sensors returns None -> DriveD2 builds StubSensors. Same CLI as drive_controller."""
import runpy, sys
sys.modules["omega_collapse.memgoal.sensors"] = None  # import raises ImportError
runpy.run_module("omega_collapse.memgoal.drive_controller", run_name="__main__")
