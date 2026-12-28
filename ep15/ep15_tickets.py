# Python with Mr P - GCSE Programming - Episode 15
# COMPLETED PROGRAM: ticket program, after both fixes

text = input("How many tickets? ")
while not text.isdigit() or int(text) < 1 or int(text) > 6:
    text = input("Enter a number from 1 to 6: ")
tickets = int(text)
total = tickets * 8
if tickets >= 4:
    total = total - 5
print("Total: £" + str(total))
