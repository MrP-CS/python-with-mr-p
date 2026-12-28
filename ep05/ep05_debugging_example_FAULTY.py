# Python with Mr P - GCSE Programming - Episode 5
# FAULTY ON PURPOSE: this is the debugging example from the video.
# Line 9 looks like English, but it is wrong.
# The dice are 2 and 3, yet the program still prints Bonus point!

import random
die1 = random.randint(1, 6)
die2 = random.randint(1, 6)
print("You rolled " + str(die1) + " and " + str(die2))
if die1 == die2 or die1 + die2 > 10:
    print("You win!")
else:
    print("Try again")
if die1 or die2 == 6:
    print("Bonus point!")
