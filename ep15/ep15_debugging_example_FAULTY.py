# Python with Mr P - GCSE Programming - Episode 15
# FAULTY ON PURPOSE: this is the debugging example from the video.
# The customer wants: 1 to 6 tickets, £8 each, £5 off for 4 or more.
# This program has TWO logic errors. Test 4 tickets, then 6 tickets.

text = input("How many tickets? ")
while not text.isdigit() or int(text) < 1 or int(text) >= 6:
    text = input("Enter a number from 1 to 6: ")
tickets = int(text)
total = tickets * 8
if tickets > 4:
    total = total - 5
print("Total: £" + str(total))
