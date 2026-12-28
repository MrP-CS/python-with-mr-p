# Python with Mr P - GCSE Programming - Episode 4
# COMPLETED PROGRAM: ticket price calculator

age = int(input("How old are you? "))
if age < 5:
    price = 0
elif age < 18:
    price = 6
else:
    price = 10
print("Your ticket costs £" + str(price))
