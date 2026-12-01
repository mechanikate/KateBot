import json, os

CONFIG = {"relative_path": os.getcwd()+"/"} # should point to where bot.py is, not where this cog is

def store_config_setting(key: str, value, overwrite = True):
    if overwrite or key not in CONFIG:
        CONFIG[key] = value
        store_config()
    return value
def retrieve_config_setting(key: str, load=True):
    if load: retrieve_config()
    return CONFIG[key] if key in CONFIG else None

def store_relative_path_config_setting(key: str, path, overwrite = True, load=True):
    if overwrite or key not in CONFIG:
        CONFIG[key] = path if path.startswith(retrieve_config_setting("relative_path", load)) else retrieve_config_setting("relative_path", load)+path
        store_config()
    return CONFIG[key]

def store_config():
    global CONFIG
    with open(retrieve_config_setting("relative_path", load=False)+"global_config.json", "w+") as f:
        json.dump(CONFIG, f)
def retrieve_config():
    global CONFIG
    with open(retrieve_config_setting("relative_path", load=False)+"global_config.json", "r") as f:
        CONFIG = json.load(f)
    return CONFIG

# shorthand functions
Sc = store_config
Rc = retrieve_config
Scs = store_config_setting
ScsRP = store_relative_path_config_setting
Rcs = retrieve_config_setting
RcsRP = retrieve_config_setting # =Rcs 

async def setup(bot): # default config
    ScsRP("economy_path", "econ/", load=False)
    ScsRP("fun_path", "fun.json")
    ScsRP("logging_path", "logging.json")
    ScsRP("reminder_path", "reminders.json")
    ScsRP("tips_path", "tips/")
