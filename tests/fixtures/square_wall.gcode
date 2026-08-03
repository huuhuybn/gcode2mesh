; gcode2mesh test fixture — 10mm square wall, 5 layers
G21 ; units in mm
G90 ; absolute positioning
G28 ; home
G0 X0 Y0 Z0.20 ; travel to start of layer 0
G1 X10 Y0 Z0.20 E4.000
G1 X10 Y10 Z0.20 E8.000
G1 X0 Y10 Z0.20 E12.000
G1 X0 Y0 Z0.20 E16.000
G0 X0 Y0 Z0.40 ; travel to start of layer 1
G1 X10 Y0 Z0.40 E20.000
G1 X10 Y10 Z0.40 E24.000
G1 X0 Y10 Z0.40 E28.000
G1 X0 Y0 Z0.40 E32.000
G0 X0 Y0 Z0.60 ; travel to start of layer 2
G1 X10 Y0 Z0.60 E36.000
G1 X10 Y10 Z0.60 E40.000
G1 X0 Y10 Z0.60 E44.000
G1 X0 Y0 Z0.60 E48.000
G0 X0 Y0 Z0.80 ; travel to start of layer 3
G1 X10 Y0 Z0.80 E52.000
G1 X10 Y10 Z0.80 E56.000
G1 X0 Y10 Z0.80 E60.000
G1 X0 Y0 Z0.80 E64.000
G0 X0 Y0 Z1.00 ; travel to start of layer 4
G1 X10 Y0 Z1.00 E68.000
G1 X10 Y10 Z1.00 E72.000
G1 X0 Y10 Z1.00 E76.000
G1 X0 Y0 Z1.00 E80.000
M104 S0 ; cool down
