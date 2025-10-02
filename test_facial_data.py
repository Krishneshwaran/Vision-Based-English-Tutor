from database.users import create_user, get_all_users

# Create a dummy user for testing
user_id = create_user("Test User", [0.1] * 128)

print("Inserted user with ID:", user_id)

print("All users:")
for user in get_all_users():
    print(user)