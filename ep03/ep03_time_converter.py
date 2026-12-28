# Python with Mr P - GCSE Programming - Episode 3
# COMPLETED PROGRAM: time converter

minutes = int(input("How many minutes? "))
hours = minutes // 60
left = minutes % 60
print(str(hours) + " hours and " + str(left) + " minutes")
