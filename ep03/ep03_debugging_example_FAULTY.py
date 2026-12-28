# Python with Mr P - GCSE Programming - Episode 3
# FAULTY ON PURPOSE: this is the debugging example from the video.
# The two operators are the wrong way round.
# There is no error message: it is a logic error. Test it with 120.

minutes = int(input("How many minutes? "))
hours = minutes % 60
left = minutes // 60
print(str(hours) + " hours and " + str(left) + " minutes")
