@echo off
rem R36S clone as a small USB monitor. Needs Python 3.14:
rem   py -3.14 -m pip install pillow numpy psutil mss
py -3.14 "%~dp0r36s_screen.py" %*
