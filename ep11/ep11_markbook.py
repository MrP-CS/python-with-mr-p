# Python with Mr P - GCSE Programming - Episode 11
# COMPLETED PROGRAM: class markbook

marks = [["Amy", 14, 18],
         ["Ben", 9, 12],
         ["Chloe", 17, 20],
         ["Dan", 11, 16]]
for student in marks:
    total = student[1] + student[2]
    print(student[0] + ": " + str(total))
