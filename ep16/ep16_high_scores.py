# Python with Mr P - GCSE Programming - Episode 16
# COMPLETED PROGRAM: high score program

score = input("Your score: ")
file = open("scores.txt", "a")
file.write(score + "\n")
file.close()

highest = 0
file = open("scores.txt", "r")
for line in file:
    number = int(line)
    if number > highest:
        highest = number
file.close()
print("High score: " + str(highest))
