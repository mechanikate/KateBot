import datetime, json
from datetime import datetime as dtdt

from discord import app_commands
from discord.ext import commands, tasks

REMINDER_PATH = "/home/kate/bots/katebot-2.0/"

intervals = {}

fix_empty_arr = lambda arr: arr if len(list(arr)) > 0 else [0]

class ReminderStorage(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def store_reminders(self):
        global intervals
        with open(f"{REMINDER_PATH}/reminders.json", "w+") as f:
            json.dump(intervals, f)

    def retrieve_reminders(self):
        global intervals
        try:
            with open(f"{REMINDER_PATH}/reminders.json", "r") as f:
                intervals = json.load(f)
        except:
            pass

class Reminders(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.bot.get_cog("ReminderStorage").retrieve_reminders()
        self.check_intervals.start()

    remind_group = app_commands.Group(name="remind", description="Various time-based reminding utilities")

    @remind_group.command(
        name="remove",
        description="Remove an interval"
    )
    async def remind_remove(self, interaction, intnum: int):
        intnum = str(intnum)
        self.bot.get_cog("ReminderStorage").retrieve_reminders()
        if(intnum not in intervals):
            await interaction.response.send_message("Invalid interval number!", ephemeral=True)
            return
        if(intervals[intnum]["user_id"] != interaction.user.id):
            await interaction.response.send_message("This is not your interval!", ephemeral=True)
            return 
        del intervals[intnum]
        self.bot.get_cog("ReminderStorage").store_reminders()
        await interaction.response.send_message(f"Successfully removed interval number {intnum}")
            
    @remind_group.command(
        name="interval",
        description="Remind on an interval"
    )
    @app_commands.describe(
        interval_period="Repetition/interval time for the reminder. Supports minutes/hours/days as m/h/d respectively.",
        start_time="Start time formatted via ISO 8601."
    )
    async def remind_interval(self, interaction, interval_period: str, start_time: str = dtdt.now().isoformat(), msg_to_send: str = "Reminder"):
        start_time = dtdt.fromisoformat(start_time)
        interval_period_unit = interval_period[-1]
        if(interval_period_unit not in ["m", "h", "d"]):
            await interaction.response.send_message("The last character for the interval_period parameter is not a unit (i.e. m/h/d)!", ephemeral=True)
            return
        interval_period_duration = float(interval_period[:-1])*{"m": 60, "h": 3600, "d": 86400}[interval_period_unit]
        if(interval_period_duration < 60):
            await interaction.response.send_message("Interval must be >= 1 minute!", ephemeral=True)
            return
        intnum = int(max(list(map(int, intervals.keys()))+[-1]))+1
        intervals[intnum] = {
            "duration": interval_period_duration,
            "start": start_time.isoformat(),
            "message": msg_to_send,
            "user_id": interaction.user.id,
            "channel_id": interaction.channel.id
        }
        self.bot.get_cog("ReminderStorage").store_reminders()
        await interaction.response.send_message(f"Reminder set! Your interval number, for future reference, is {intnum}.")
    @tasks.loop(seconds=1.0)
    async def check_intervals(self):
        global intervals
        nowtime = int(dtdt.now().timestamp())
        for intnum, interval in intervals.items():
            time_since_start = nowtime-int(dtdt.fromisoformat(interval["start"]).timestamp())
            if(time_since_start == 0 or (time_since_start % interval["duration"]) != 0):
                continue
            channel = self.bot.get_channel(interval["channel_id"])
            sanitized_message = interval["message"].replace("@", "\\@")
            await channel.send(f"""
<@{interval['user_id']}>: {sanitized_message}
-# KateBot reminder. first started: {interval['start']}, interval time: {interval['duration']} seconds, user id: {interval['user_id']}, channel id: {interval['channel_id']}, intnum: {intnum}
""")
async def setup(bot):
    await bot.add_cog(ReminderStorage(bot))
    await bot.add_cog(Reminders(bot))
