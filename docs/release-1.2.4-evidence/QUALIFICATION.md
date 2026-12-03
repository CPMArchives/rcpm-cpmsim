Application source: d69654e1d6cf54c286d0d75f0d8346588a15e6e0
Original native run: 47115309973
Supplemental run: 47123620391
Published 1.2.3 archive DIR: 68.283 seconds; frozen 1.2.4: 72.434 seconds.
The 45-second test allowance was too short on the hosted Mac. The bounded allowance is 180 seconds.
No application binaries, guest media or operator configuration were changed by this correction.
To repeat the current archive regression, set PYTHONPATH to the extracted package source/rcpm directory and run QUALIFY-1.2.4.py --package BOARD --output NEW_DIRECTORY.
