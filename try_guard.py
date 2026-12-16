from core.guard import validate_sql

print(validate_sql("SELECT * FROM Track WHERE Name = 'Drop the Bass'"))
print(validate_sql("DROP TABLE Artist"))