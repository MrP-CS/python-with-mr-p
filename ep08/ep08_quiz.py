# Python with Mr P - GCSE Programming - Episode 8
# COMPLETED PROGRAM: quiz that keeps score

print("Welcome to the quiz!")
score = 0
answer = input("What is the capital of France? ")
if answer == "Paris":
    print("Correct!")
    score = score + 1
else:
    print("No, it is Paris")
answer = input("How many bits are in a byte? ")
if answer == "8":
    print("Correct!")
    score = score + 1
else:
    print("No, it is 8")
print("You scored " + str(score) + " out of 2")
