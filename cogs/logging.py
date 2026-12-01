import discord, datetime, json, re

from cogs.config import Scs, ScsRP, Rcs, RcsRP
from discord import app_commands
from discord.ext import commands

LOG_DATA_PATH = RcsRP("logging_path")
MESSAGE_LOG_BACKUP_CHANNEL_ID = 1410220669773287486 # channel to backup message log deletions


fix_spoilers = lambda text: text + "||" if text.count("||") % 2 == 1 else text # add || to end of message if it's unbalanced (this will mess up but it saves people from being spoiled)
fix_tags = lambda text: fix_spoilers(text).replace("*", "\\*").replace("`", "\\`").replace("_", "\\_").replace("-", "\\-")
remove_spoilers = lambda text: re.sub(r"(\|\|)|( )", "", text) # remove all spoilers AND SPACES from message to get its uniqueness if edited

class LoggerStorage(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.DO_NOT_TRACK_IDS, self.TRACKING_SERVERS = {}, {}
        self.retrieve()

    def store(self):
        with open(LOG_DATA_PATH, "w+") as f:
            json.dump({
                "do_not_track": self.DO_NOT_TRACK_IDS,
                "tracking_servers": self.TRACKING_SERVERS
            }, f)
    def retrieve(self):
        try:
            with open(LOG_DATA_PATH, "r") as f:
                dat = json.load(f)
                self.DO_NOT_TRACK_IDS, self.TRACKING_SERVERS = dat["do_not_track"], dat["tracking_servers"]
        except:
            self.DO_NOT_TRACK_IDS = { # don't track these users for message modifications (mudae, dyno, wordle)
                1086408618762588180: [432610292342587392, 1307052801687420981, 1211781489931452447, 1145363441524166758, 655390915325591629], 
                1084421458819829841: [432610292342587392, 1307052801687420981, 1211781489931452447, 1145363441524166758, 655390915325591629]
            }
            self.TRACKING_SERVERS = { # server id to logging channel id
                1084421458819829841: 1380937180628783254, 
                1086408618762588180: 1276589603574255739
            }

    def set_server_log_channel(self, server_id: int, channel_id: int):
        self.retrieve()
        self.TRACKING_SERVERS[str(server_id)] = channel_id
        self.store()
    def clear_server_log_channel(self, server_id: int):
        self.retrieve()
        del self.TRACKING_SERVERS[str(server_id)]
        self.store()
    def get_server_log_channel(self, server_id: int):
        self.retrieve()
        return self.TRACKING_SERVERS[str(server_id)] if str(server_id) in self.TRACKING_SERVERS else -1
    
    def add_do_not_track_member(self, server_id: int, user_id: int):
        self.retrieve()
        if str(server_id) not in self.DO_NOT_TRACK_IDS:
            return
        self.DO_NOT_TRACK_IDS[str(server_id)].append(user_id)
        self.store()
    def remove_do_not_track_member(self, server_id: int, user_id: int):
        self.retrieve()
        if user_id not in self.DO_NOT_TRACK_IDS[str(server_id)]:
            return
        self.DO_NOT_TRACK_IDS[str(server_id)].remove(user_id)
        self.store()
    def get_do_not_track_members(self, server_id: int):
        self.retrieve()
        return self.DO_NOT_TRACK_IDS[str(server_id)]
    def is_do_not_track_member(self, server_id: int, user_id: int):
        self.retrieve()
        if str(server_id) not in self.DO_NOT_TRACK_IDS:
            self.DO_NOT_TRACK_IDS[str(server_id)] = []
            self.store()
            return False
        return user_id in self.DO_NOT_TRACK_IDS[str(server_id)]


class Logging(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    logging_group = app_commands.Group(name="logging", description="Various logging utilities")
    
    def should_skip_log(self, message=None, after=None): # check if bot should skip logging this edit/deletion
        storage = self.bot.get_cog("LoggerStorage")
        should_skip = (message is not None and after is not None and message.content == "" and after.content != "")
        should_skip = should_skip or (storage.is_do_not_track_member(message.guild.id, message.author.id))
        should_skip = should_skip or (storage.get_server_log_channel(message.guild.id) == -1)
        return should_skip

    @commands.Cog.listener()
    async def on_message_delete(self, message): # When message in deleted
        storage = self.bot.get_cog("LoggerStorage")
        log_channel_id = storage.get_server_log_channel(message.guild.id)
        if(message.author.id == self.bot.user.id and message.channel.id == log_channel_id):
            channel = await self.bot.fetch_channel(MESSAGE_LOG_BACKUP_CHANNEL_ID)
            await channel.send(embed=message.embeds[0])
            return
        if(self.should_skip_log(message)):
            return
        deletion_log_channel = await self.bot.fetch_channel(log_channel_id)
        embed = discord.Embed(color=0xaa0000) # set up embed with red color
        embed.set_author(name=f"Message deletion from OP {message.author.name} in #{message.channel.name}", icon_url=message.author.avatar.url) # Set pfp icon for OP of message
        embed.add_field(name="", value=message.content+"\n\n[**Click to jump to message!**]("+message.jump_url+")")
        embed.timestamp = datetime.datetime.now(datetime.UTC)
        await deletion_log_channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_message_edit(self, message, after):
        storage = self.bot.get_cog("LoggerStorage")
        log_channel_id = storage.get_server_log_channel(message.guild.id)
        if(remove_spoilers(message.content) == remove_spoilers(after.content) or self.should_skip_log(message,after)): # sometimes the bot bugs and detects edits when there are none, so we check here
            return 
        deletion_log_channel = await self.bot.fetch_channel(log_channel_id)
        embed = discord.Embed(color=0xaaaa00) # set up embed with yellow color
        embed.set_author(name=f"Message revision by {message.author.name} in #{message.channel.name}", icon_url=message.author.avatar.url)
        embed.add_field(name="", value="**Before**\n"+fix_tags(message.content)+"\n\n**After**\n"+fix_tags(after.content)+"\n\n[**Click to jump to message!**]("+message.jump_url+")")
        embed.timestamp = datetime.datetime.now(datetime.UTC)
        await deletion_log_channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_invite_create(self, invite):
        storage = self.bot.get_cog("LoggerStorage")
        log_channel_id = storage.get_server_log_channel(invite.guild.id)
        if(storage.is_do_not_track_member(invite.guild.id, invite.inviter.id) or storage.get_server_log_channel(invite.guild.id) == -1):
            return
        log_channel = await self.bot.fetch_channel(log_channel_id)
        embed = discord.Embed(color=0x66bbcc) # set up embed with cyan-ish color
        embed.set_author(name=f"Invite created by {invite.inviter.name} in #{invite.channel.name}", icon_url=invite.inviter.avatar.url) # Set pfp icon to the inviter
        embed.add_field(name="URL", value=f"`{invite.url}`", inline=False)
        embed.add_field(name="Max uses", value=f"`{"∞" if invite.max_uses == 0 else invite.max_uses}`", inline=False)
        embed.add_field(name="Max age (seconds)", value=f"`{"∞" if invite.max_age == 0 else invite.max_age}`", inline=False)
        embed.timestamp = datetime.datetime.now(datetime.UTC)
        await log_channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_update(self, before, after):
        storage = self.bot.get_cog("LoggerStorage")
        log_channel_id = storage.get_server_log_channel(after.guild.id)
        if(storage.is_do_not_track_member(after.guild.id, after.id) or storage.get_server_log_channel(after.guild.id) == -1):
            return
        log_channel = await self.bot.fetch_channel(log_channel_id)
        xored_roles = set(before.roles).symmetric_difference(set(after.roles))

        added_roles = []
        removed_roles = []
        for role in xored_roles:
            if role in before.roles:
                removed_roles.append(role)
            else:
                added_roles.append(role)
        added_roles_label = ", ".join([r.mention for r in added_roles])
        removed_roles_label = ", ".join([r.mention for r in removed_roles])

        embed = discord.Embed(color=0x66bbcc)
        embed.set_author(name=f"Member update by {after.name}", icon_url=after.avatar.url)
        changes = 0
        if before.nick != after.nick:
            embed.add_field(name="Nickname change", value=f"**Before**\n`{before.nick}`\n\n**After**\n`{after.nick}`")
            changes += 1
        if len(added_roles) > 0:
            embed.add_field(name="Added roles", value=added_roles_label, inline=False)
            changes += 1
        if len(removed_roles) > 0:
            embed.add_field(name="Removed roles", value=removed_roles_label, inline=False)
            changes += 1
        embed.timestamp = datetime.datetime.now(datetime.UTC)
        if changes > 0:
            await log_channel.send("", allowed_mentions=discord.AllowedMentions.none(), embed=embed)

    @commands.Cog.listener()
    async def on_invite_delete(self, invite):
        storage = self.bot.get_cog("LoggerStorage")
        log_channel_id = storage.get_server_log_channel(invite.guild.id)
        if(storage.get_server_log_channel(invite.guild.id) == -1):
            return
        log_channel = await self.bot.fetch_channel(log_channel_id)
        embed = discord.Embed(color=0x66bbcc) # set up embed with cyan-ish color
        embed.set_author(name=f"Invite deleted") 
        embed.add_field(name="URL", value=f"`{invite.url}`", inline=False)
        embed.timestamp = datetime.datetime.now(datetime.UTC)
        await log_channel.send(embed=embed)


    @logging_group.command( # add channel to logging
        name="setchannel",
        description="Set logging channel"
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def set_log_channel(self, interaction, channel: discord.TextChannel):
        self.bot.get_cog("LoggerStorage").set_server_log_channel(interaction.guild.id, channel.id)
        await interaction.response.send_message(f"Set this server's logging location to channel id {channel.id}")

    @logging_group.command( # add channel to logging
        name="getchannel",
        description="Get logging channel ID"
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def get_log_channel(self, interaction):
        channel_id = self.bot.get_cog('LoggerStorage').get_server_log_channel(interaction.guild.id)
        if channel_id < 0:
            await interaction.response.send_message(f"This server's logging is disabled!")
            return
        await interaction.response.send_message(f"This server's logging location is <#{channel_id}>")

    @logging_group.command( # add user to do-not-track list
        name="donttrack",
        description="Do not log user's message edits/deletions"
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def dont_track_user(self, interaction, user: discord.User):
        storage = self.bot.get_cog("LoggerStorage")
        if(storage.is_do_not_track_member(interaction.guild.id, user.id)):
            await interaction.response.send_message("User is already in do-not-track list!", ephemeral=True)
            return
        storage.add_do_not_track_member(interaction.guild.id, user.id)
        await interaction.response.send_message("Success!", ephemeral=True)

    @logging_group.command( # add user to do-not-track list
        name="retrack",
        description="Undo disabling logging user's message edits/deletions"
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def do_track_user(self, interaction, user: discord.User):
        storage = self.bot.get_cog("LoggerStorage")
        storage.remove_do_not_track_member(interaction.guild.id, user.id)
        await interaction.response.send_message("Success!", ephemeral=True)


async def setup(bot):
    await bot.add_cog(LoggerStorage(bot))
    await bot.add_cog(Logging(bot))
