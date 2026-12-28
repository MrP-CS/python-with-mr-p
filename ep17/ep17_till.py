# Python with Mr P - GCSE Programming - Episode 17
# COMPLETED PROGRAM: snack bar till

def get_price():
    price = float(input("Price (0 to finish): "))
    while price < 0:
        price = float(input("Not valid. Price: "))
    return price

total = 0
items = 0
price = get_price()
while price != 0:
    total = total + price
    items = items + 1
    price = get_price()
if total > 15:
    # 10% off orders over £15
    total = total * 0.9
print("Items: " + str(items))
print("Total: £" + str(total))
