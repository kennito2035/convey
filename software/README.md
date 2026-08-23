# software - live plotter

`plot_serial.py` plots the eight ADS1299 channels (in µV, using LSB = 2·4.5 V / gain / 2²⁴) and the
IMU accelerometer from the reference firmware's CSV stream.

```bash
pip install -r requirements.txt
python plot_serial.py --port COM5          # live, firmware in CSV mode ('c')
python plot_serial.py --demo               # SYNTHETIC data, no hardware, for demos only
```

`--demo` exists so the UI can be shown before the board exists; its title says **SYNTHETIC** and
nothing it shows is a measurement. The binary frame format (`'b'` mode: `A5 5A, seq16, ads[27],
imu[14], CRC-8/MAXIM`) is defined in `firmware/convey_host_esp32s3/frame.h` for a future
high-rate recorder.
