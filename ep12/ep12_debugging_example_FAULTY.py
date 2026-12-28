# Python with Mr P - GCSE Programming - Episode 12
# FAULTY ON PURPOSE: this is the debugging example from the video.
# A fourth question has been added on the last line.
# The first three questions work. Then read the error message.

def ask(question, correct):
    answer = input(question)
    if answer.lower() == correct.lower():
        print("Correct!")
    else:
        print("No, it is " + correct)

ask("What is the capital of France? ", "Paris")
ask("How many bits are in a byte? ", "8")
ask("Which language is this quiz in? ", "Python")
ask("What is 7 x 8? ")
