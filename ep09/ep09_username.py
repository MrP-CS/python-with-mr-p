# Python with Mr P - GCSE Programming - Episode 9
# COMPLETED PROGRAM: username generator

first = input("First name: ")
last = input("Last name: ")
username = first[0] + last
username = username.lower()
print("Your username is " + username)
print("It has " + str(len(username)) + " characters")
