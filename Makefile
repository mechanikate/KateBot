BOT_SECRET = abcdefghijklmnopqrstuvwxyz-ABCDEFGHIJKLMNOPQRSTUVWXYZ

all: run

install:
	python -m venv environ
	. environ/bin/activate
	pip install -r requirements.txt

run:
	. environ/bin/activate
	BOT_SECRET="${BOT_SECRET}" python bot.py 

clean: clean-packages

clean-packages:
	rm -rf environ/

clean-data:
	rm -rf econ/*.json fun.json logging.json quotes.json reminders.json tips.json  
