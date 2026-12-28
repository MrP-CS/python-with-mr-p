# Python with Mr P - GCSE Programming - Episode 14
# COMPLETED PROGRAM: ticket program with validation

text = input("How many tickets? ")
# keep asking until the input is a whole number from 1 to 6
while not text.isdigit() or int(text) < 1 or int(text) > 6:
    text = input("Enter a number from 1 to 6: ")
tickets = int(text)
print("Total: £" + str(tickets * 8))
