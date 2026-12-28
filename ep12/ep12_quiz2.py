# Python with Mr P - GCSE Programming - Episode 12
# COMPLETED PROGRAM: quiz with a procedure

def ask(question, correct):
    answer = input(question)
    if answer.lower() == correct.lower():
        print("Correct!")
    else:
        print("No, it is " + correct)

ask("What is the capital of France? ", "Paris")
ask("How many bits are in a byte? ", "8")
ask("Which language is this quiz in? ", "Python")
ask("What is 7 x 8? ", "56")
