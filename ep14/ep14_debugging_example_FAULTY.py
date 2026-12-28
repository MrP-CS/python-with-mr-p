# Python with Mr P - GCSE Programming - Episode 14
# FAULTY ON PURPOSE: this is the debugging example from the video.
# This should reject any number that is not from 1 to 6.
# Type 7. It is accepted. Why?

tickets = int(input("How many tickets? "))
while tickets < 1 and tickets > 6:
    tickets = int(input("Enter a number from 1 to 6: "))
print("Total: £" + str(tickets * 8))
