# Python with Mr P - GCSE Programming - Episode 2
# COMPLETED PROGRAM: shopping total calculator

DELIVERY = 2.5
item = input("What are you buying? ")
price = float(input("Price of one? "))
quantity = int(input("How many? "))
total = price * quantity + DELIVERY
print("Total: £" + str(total))
