# Python with Mr P - GCSE Programming - Episode 2
# FAULTY ON PURPOSE: this is the debugging example from the video.
# The last line tries to join text to a float.
# Run it to see the TypeError, then fix it with str().

item = input("What are you buying? ")
price = float(input("Price of one? "))
quantity = int(input("How many? "))
total = price * quantity
print("Total: £" + total)
