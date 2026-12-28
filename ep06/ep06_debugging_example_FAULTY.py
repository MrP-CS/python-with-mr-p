# Python with Mr P - GCSE Programming - Episode 6
# FAULTY ON PURPOSE: this is the debugging example from the video.
# This should ask ten questions.
# Count how many it really asks. Then look at the range.

table = int(input("Which times table? "))
score = 0
for i in range(1, 10):
    answer = int(input(str(i) + " x " + str(table) + " = "))
    if answer == i * table:
        score = score + 1
print("You scored " + str(score) + " out of 10")
