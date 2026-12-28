# Python with Mr P - GCSE Programming - Episode 16
# FAULTY ON PURPOSE: this is the debugging example from the video.
# This should add up the scores in the file.
# Run it, and read the error message. What data type is line?

file = open("scores.txt", "r")
total = 0
for line in file:
    total = total + line
file.close()
print(total)
