import discord

from discord import app_commands
from discord.ext import commands

SYNC_SLASH_MESSAGE = "!!!syncslash"
OWNER_ID = 292043731237076992

message_runners = {}

class Utility(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message):
        if(message.content == SYNC_SLASH_MESSAGE and message.author.id == OWNER_ID):
            print("* syncing slash commands...")
            await self.bot.tree.sync()
            print("\\--> [PASS] synced")
    @app_commands.command( # echo command
        name = "echo",
        description = "Repeats what you say"
    )
    @app_commands.allowed_installs(guilds=True, users=True) # allow via dms and installation as apps
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    async def echo_text(self, interaction, msg: str):
        await interaction.response.send_message(msg.replace("@", "\\@"))
        response_msg = await interaction.original_response()
        message_runners[response_msg.id] = (interaction.user.id, interaction.channel)

    @app_commands.command(
        name = "editecho",
        description = "Edit a previous /echo message"
    )
    @app_commands.allowed_installs(guilds=True, users=True) # allow via dms and installation as apps
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    async def edit_echo_text(self, interaction, msg_id: str, msg: str):
        try:
            msg_id = int(msg_id)
        except:
            await interaction.response.send_message("This is not a message ID!", ephemeral=True)
            return
        if msg_id not in message_runners:
            await interaction.response.send_message("This message id doesn't exist/is invalid!", ephemeral=True)
            return
        user_id, channel = message_runners[msg_id]
        if user_id != interaction.user.id:
            await interaction.response.send_message("This message isn't yours!", ephemeral=True)
            return
        to_edit = await channel.fetch_message(msg_id)
        await to_edit.edit(content=msg)
        await interaction.response.send_message("Done", ephemeral=True)
        
async def setup(bot):
    await bot.add_cog(Utility(bot))
