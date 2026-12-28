# Python with Mr P - GCSE Programming - Episode 7
# COMPLETED PROGRAM: number guessing game

import random
secret = random.randint(1, 20)
guess = 0
while guess != secret:
    guess = int(input("Guess the number: "))
    if guess < secret:
        print("Too low")
    elif guess > secret:
        print("Too high")
print("Correct!")
