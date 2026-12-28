# Python with Mr P - GCSE Programming - Episode 10
# COMPLETED PROGRAM: high score analyser

scores = [120, 85, 200, 150, 95]
total = 0
highest = scores[0]
for score in scores:
    total = total + score
    if score > highest:
        highest = score
print("Highest: " + str(highest))
print("Average: " + str(total / len(scores)))
