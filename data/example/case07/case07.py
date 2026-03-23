import os

def execute_unpack_safe(validated_filename):
    os.system('tar xf ' + validated_filename)

def process_package_safe(user_input: str):
    if not user_input.endswith(".tar"):
        return
    
    basename = user_input[:-4]
    if not basename.isalnum():
        return
        
    execute_unpack_safe(user_input)

def cmd_main_safe():
    user_input = "normal_package.tar"
    process_package_safe(user_input)

if __name__ == "__main__":
    cmd_main_safe()