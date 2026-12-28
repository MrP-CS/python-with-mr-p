# Python with Mr P - GCSE Programming - Episode 17
# FAULTY ON PURPOSE: this is the debugging example from the video.
# Orders over £15 should get 10% off.
# Expected result for £8 and £12: a total of £18. Run it.

total = 0
items = 0
price = float(input("Price (0 to finish): "))
while price != 0:
    total = total + price
    items = items + 1
    price = float(input("Price (0 to finish): "))
if total > 15:
    total = total * 0.1
print("Items: " + str(items))
print("Total: £" + str(total))
