# Python with Mr P - GCSE Programming - Episode 8
# FAULTY ON PURPOSE: this is the debugging example from the video.
# Both answers are correct, but the score is 1 out of 2.
# Watch the score in the variables panel. Which line changes it back?

print("Welcome to the quiz!")
score = 0
answer = input("What is the capital of France? ")
if answer == "Paris":
    print("Correct!")
    score = score + 1
else:
    print("No, it is Paris")
score = 0
answer = input("How many bits are in a byte? ")
if answer == "8":
    print("Correct!")
    score = score + 1
else:
    print("No, it is 8")
print("You scored " + str(score) + " out of 2")
