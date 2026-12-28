# Python with Mr P - GCSE Programming - Episode 13
# COMPLETED PROGRAM: quiz with a function

def ask(question, correct):
    answer = input(question)
    if answer.lower() == correct.lower():
        print("Correct!")
        return 1
    else:
        print("No, it is " + correct)
        return 0

score = 0
score = score + ask("What is the capital of France? ", "Paris")
score = score + ask("How many bits are in a byte? ", "8")
print("You scored " + str(score) + " out of 2")
