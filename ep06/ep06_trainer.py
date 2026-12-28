# Python with Mr P - GCSE Programming - Episode 6
# COMPLETED PROGRAM: times-table trainer

table = int(input("Which times table? "))
score = 0
for i in range(1, 6):
    answer = int(input(str(i) + " x " + str(table) + " = "))
    if answer == i * table:
        score = score + 1
print("You scored " + str(score) + " out of 5")
