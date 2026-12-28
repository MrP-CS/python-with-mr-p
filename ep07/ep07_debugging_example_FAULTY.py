# Python with Mr P - GCSE Programming - Episode 7
# FAULTY ON PURPOSE: this is the debugging example from the video.
# The input line has been moved above the loop.
# WARNING: this never stops. Press the Stop button in your editor.

import random
secret = random.randint(1, 20)
guess = 0
guess = int(input("Guess the number: "))
while guess != secret:
    if guess < secret:
        print("Too low")
    elif guess > secret:
        print("Too high")
print("Correct!")
