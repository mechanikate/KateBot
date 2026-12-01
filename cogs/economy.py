import asyncio, discord, json, math, random, logging

from cogs.config import Scs, ScsRP, Rcs, RcsRP
from discord import app_commands
from discord.ext import commands

ECON_PATH=RcsRP("economy_path")

format_balance = lambda balance: "${balance:.2f}".format(balance=balance)

class Economy(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        
    def retrieve_data(self, server_id: int):
        data = {"odds_power": 3, "balances": {}, "payout_mults": {"win": 1.5, "blackjack": 2, "forfeit": 0.5}, "userstore": {}}
        try:
            with open(f"{ECON_PATH}/{server_id}.json", "r") as f:
                data = json.load(f)
        except json.JSONDecodeError, FileNotFoundError:
            self.save_data(data, server_id)
        return data

    def save_data(self, data, server_id: int):
        with open(f"{ECON_PATH}/{server_id}.json", "w+") as f:
            json.dump(data, f)

    def retrieve_balance(self, user_id: str, server_id: int):
        data = self.retrieve_data(server_id)
        if(str(user_id) not in data["balances"]):
            data["balances"][str(user_id)] = 100
            self.save_data(data, server_id)
        return data["balances"][str(user_id)]
    
    def store_balance(self, user_id, amount: float, server_id: int):
        data = self.retrieve_data(server_id)
        data["balances"][str(user_id)] = amount
        self.save_data(data, server_id)

    def retrieve_odds_power(self, server_id: int):
        data = self.retrieve_data(server_id)
        return data["odds_power"]
    
    def store_odds_power(self, odds_power: int, server_id: int):
        data = self.retrieve_data(server_id)
        data["odds_power"]=odds_power
        self.save_data(data, server_id)

    def store_payout_mults(self, payout_mults, server_id: int):
        data = self.retrieve_data(server_id)
        data["payout_mults"] = payout_mults
        self.save_data(data, server_id)

    def retrieve_payout_mults(self, server_id: int):
        data = self.retrieve_data(server_id)
        if("payout_mults" not in data):
            data["payout_mults"] = {"win": 1.5, "blackjack": 2, "forfeit": 0.5}
        return data["payout_mults"]

    def store_user_data(self, user_id: str, val, server_id: int):
        data = self.retrieve_data(server_id)
        if("userstore" not in data or str(user_id) not in data["userstore"]):
            data["userstore"] = {}
            data["userstore"][str(user_id)] = {"multigamble": 1}
        data["userstore"][str(user_id)] = val
        self.save_data(data, server_id)

    def retrieve_user_data(self, user_id: str, server_id: int):
        data = self.retrieve_data(server_id)
        if("userstore" not in data):
            data["userstore"] = {}
        if("userstore" not in data or str(user_id) not in data["userstore"]):
            data["userstore"][str(user_id)] = {"multigamble": 1}
        return data["userstore"][str(user_id)]

# regular economy activities e.g. viewing balances, viewing leaderboard of server, admin balance commands
class RegularActivities(commands.Cog):

    admin_commands = app_commands.Group(name="adminbalances", description="Economy management commands for server admins")
    admin_payout_commands = app_commands.Group(name="adminpayouts", description="Blackjack payout percentage commands for server admins")

    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="balance",
        description="Get your current account balance from gambling"
    )
    @app_commands.describe(
        user="(Optional) The user to get the balance of. Defaults to the sender"
    )
    async def balance(self, interaction: discord.Interaction, user: discord.User = None):
        if(user is None):
            user = interaction.user
        user_id = str(user.id)
        economy = self.bot.get_cog("Economy")
        balance = economy.retrieve_balance(user_id, interaction.guild.id) 
        await interaction.response.send_message(f"{user.name} has {format_balance(balance)}.")

    @app_commands.command(
        name="leaderboard",
        description="Get the richest members of the server"
    )
    async def leaderboard(self, interaction: discord.Interaction):
        i = 0
        economy = self.bot.get_cog("Economy")
        embed = discord.Embed(title="Leaderboard")
        for user_id, balance in sorted(economy.retrieve_data(interaction.guild.id)["balances"].items(), key=lambda v: v[1], reverse=True):
            if(i > 25):
                break
            user = await self.bot.fetch_user(user_id)
            if not user: 
                continue
            embed.add_field(name=f"{user.name}: {format_balance(balance)}", value="", inline=False)
            i+=1
        await interaction.response.send_message(embed=embed)

    # /admin ...
    @admin_commands.command(
        name="set",
        description="Set user's balance"
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def admin_set(self, interaction: discord.Interaction, new_balance: float, target_user: discord.User = None):
        if(target_user is None):
            target_user = interaction.user
        user_id = str(target_user.id)
        economy = self.bot.get_cog("Economy")
        try:
            economy.store_balance(user_id, new_balance, interaction.guild.id)
            await interaction.response.send_message(f"Set balance of {target_user.name} to {format_balance(new_balance)}.")
        except:
            await interaction.response.send_message(f"Failed to set balance of {target_user.name} to {format_balance(new_balance)}, please send mechanikate a notice about this.")

    @admin_commands.command(
        name="give",
        description="Give user money"
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def admin_give(self, interaction: discord.Interaction, amount: float, target_user: discord.User = None):
        if(target_user is None):
            target_user = interaction.user
        user_id = str(target_user.id)
        economy = self.bot.get_cog("Economy")
        try:
            balance = economy.retrieve_balance(user_id, interaction.guild.id)
            new_balance = balance + amount
            economy.store_balance(user_id, new_balance, interaction.guild.id)
            await interaction.response.send_message(f"Set balance of {target_user.name} from {format_balance(balance)} to {format_balance(new_balance)}.")
        except:
            await interaction.response.send_message(f"Failed to set balance of {target_user.name} from {format_balance(balance)} to {format_balance(new_balance)}, please send mechanikate a notice about this.")

    @admin_commands.command(
        name="remove",
        description="Remove user money"
    )
    @app_commands.checks.has_permissions(administrator=True)
    async def admin_remove(self, interaction: discord.Interaction, amount: float, target_user: discord.User = None):
        if(target_user is None):
            target_user = interaction.user
        user_id = str(target_user.id)
        economy = self.bot.get_cog("Economy")
        try:
            balance = economy.retrieve_balance(user_id, interaction.guild.id)
            new_balance = balance - amount
            economy.store_balance(user_id, new_balance, interaction.guild.id)
            await interaction.response.send_message(f"Set balance of {target_user.name} from {format_balance(balance)} to {format_balance(new_balance)}.")
        except:
            await interaction.response.send_message(f"Failed to set balance of {target_user.name} from {format_balance(balance)} to {format_balance(new_balance)}, please send mechanikate a notice about this.")

    async def econ_set_handler(self, interaction, setter_function, params=["user_id", "value", "guild_id"], target_user: discord.User = None, value=0, getter_function = lambda economy: None):
        if(target_user is None):
            target_user = interaction.user
        user_id = str(target_user.id)
        economy = self.bot.get_cog("Economy")
        spec_params = []
        if("user_id" in params):
            spec_params.append(user_id)
        if("value" in params):
            spec_params.append(value)
        if("guild_id" in params):
            spec_params.append(interaction.guild.id)
        prev = getter_function(economy, *spec_params)
        try:
            prev_copy = prev.copy()
            curr = await setter_function(economy, prev, *spec_params)
            return 1, prev_copy, curr
        except:
            return 0, prev, None

    async def econ_set_mult_handler(self, interaction, multiplier: float, prop_name: str):
        async def setter_func(economy, prev, value, guild_id):
            prev[prop_name] = value
            economy.store_payout_mults(prev, guild_id)
            return value
        ret_code, prev, curr = await self.econ_set_handler(interaction, setter_func, params=["value", "guild_id"], value=multiplier, getter_function = lambda economy, val, guild_id: economy.retrieve_payout_mults(guild_id))
        await interaction.response.send_message(f"Set {prop_name} multiplier from {prev[prop_name]}x to {curr}x." if ret_code else f"Failed to set {prop_name} multiplier from {prev[prop_name]}x to {multiplier}x, please send mechanikate a notice about this.")

    @admin_payout_commands.command(name="win")
    @app_commands.checks.has_permissions(administrator=True)
    async def admin_set_win(self, interaction: discord.Interaction, multiplier: float = 1.5):
        await self.econ_set_mult_handler(interaction, multiplier, "win")
    @admin_payout_commands.command(name="blackjack")
    @app_commands.checks.has_permissions(administrator=True)
    async def admin_set_blackjack(self, interaction: discord.Interaction, multiplier: float = 2.0):
        await self.econ_set_mult_handler(interaction, multiplier, "blackjack")
    @admin_payout_commands.command(name="forfeit")
    @app_commands.checks.has_permissions(administrator=True)
    async def admin_set_forfeit(self, interaction: discord.Interaction, multiplier: float = 0.5):
        await self.econ_set_mult_handler(interaction, multiplier, "forfeit")

# gamba gamba gamba
class Gambling(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # the secret algorithm-based /gamble command!
    @app_commands.command(
        name="gamble",
        description="Gamble your life savings"
    )
    async def gamble(self, interaction: discord.Interaction, amount: int = 1):
        """ 
        Gambles 1 dollar at a time. Odds start at P(0.5) to gain anywhere from $0.75 to $1.33 (uniformly distributed), earnings *and* rarity of winning doubles every 3 wins on a per-server basis.
        """
        if(amount < 1): 
            await interaction.response.send_message("You're gambling nothing? Loser.")
            return
        user_id = str(interaction.user.id)
        economy = self.bot.get_cog("Economy")
        if(amount > economy.retrieve_user_data(interaction.user.id, interaction.guild.id)["multigamble"]):
            await interaction.response.send_message("Your multigamble is too low to gamble that many times at once!")
            return
        net_income = 0
        for run_ct in range(amount):
            balance = economy.retrieve_balance(user_id, interaction.guild.id)
            cap = 2**(economy.retrieve_odds_power(interaction.guild.id)//3)
            rand = random.randint(1,cap)
            if(rand == cap): # if P(0.5**floor(odds_power/3)) chance hits, then mark as win
                winnings = cap+random.uniform(-cap/10, 2*cap) # this should make /gamble a net gain overall
                net_income += winnings
                economy.store_balance(user_id, balance+winnings, interaction.guild.id) # add winnings
                economy.store_odds_power(economy.retrieve_odds_power(interaction.guild.id)+1, interaction.guild.id) # increment odds power
            else: # loss code
                economy.store_balance(user_id, balance-1, interaction.guild.id) # remove $1 from gambler balance
                net_income -= 1
        if(net_income > 0):
            await interaction.response.send_message(f"You win {format_balance(net_income)}!") # send loss message
        elif(net_income == 0):
            await interaction.response.send_message(f"You... broke even, somehow?") # send neutral message
        else:
            await interaction.response.send_message(f"You lost {format_balance(-net_income)} :(") # send loss message

    @app_commands.command(
        name="blackjack",
        description="Play blackjack against the bot"
    )
    @app_commands.describe(
        wager="(Defaults to $1.00) How much to wager against the bot"
    )
    async def blackjack(self, interaction: discord.Interaction, wager: float = 1.0):
        economy = self.bot.get_cog("Economy")
        view = BlackjackView(wager, self.bot, interaction) # generate the fancy embed
        if(wager > max(5,economy.retrieve_balance(interaction.user.id, interaction.guild.id))): # safety net for if user gambles far more than they should be able to
            await interaction.response.send_message("You can only gamble up to your balance (or $5 if you have <$5)!")
            return
        economy.store_balance(interaction.user.id, economy.retrieve_balance(interaction.user.id, interaction.guild.id)-wager, interaction.guild.id) # withdraw wager from account
        await interaction.response.send_message(embed=BlackjackView.make_blackjack_embed(interaction, view.blackjack), view=view) # send the embed to user
    @app_commands.command(
        name="store",
        description="Buy gamba upgrades"
    )
    async def gamble_store(self, interaction: discord.Interaction):
        economy = self.bot.get_cog("Economy")
        view = UpgradeView(self.bot, interaction) # generate the fancy embed
        await interaction.response.send_message(embed=view.make_upgrade_embed(interaction), view=view) # send the embed to user

class UpgradeView(discord.ui.View):
    def __init__(self, bot, start_interaction):
        super().__init__()
        self.bot = bot
        self.start_interaction = start_interaction

    def make_upgrade_embed(self, interaction):
        economy = self.bot.get_cog("Economy")
        dat = economy.retrieve_user_data(interaction.user.id, interaction.guild.id)
        embed = discord.Embed(title=f"Upgrades of {interaction.user.name}")
        embed.add_field(name=f"Multigamble ({dat['multigamble']})", value=f"{format_balance(40*7**math.log(dat['multigamble'],2))}", inline=False)
        return embed

    @discord.ui.button(label="Multigamble", style=discord.ButtonStyle.red) # first button, equiv. to hitting in blackjack
    async def upgrade_multigamble(self, interaction: discord.Interaction, button: discord.ui.Button):
        economy = self.bot.get_cog("Economy")
        balance = economy.retrieve_balance(interaction.user.id, interaction.guild.id)
        dat = economy.retrieve_user_data(interaction.user.id, interaction.guild.id)
        print(dat)
        price = 40*7**math.log(dat["multigamble"],2)
        if(dat["multigamble"] >= 1024):
            await interaction.response.send_message("The max you can get on multigamble is 1,024 rolls at once. Sorry!", ephemeral=True)
        if(balance < price):
            await interaction.response.send_message(f"You need more money! This costs {format_balance(price)} and you only have {format_balance(balance)}.", ephemeral=True)
            return
        dat["multigamble"] *= 2
        print(dat)
        economy.store_balance(interaction.user.id, balance-price, interaction.guild.id)
        economy.store_user_data(interaction.user.id, dat, interaction.guild.id)
        await interaction.response.send_message(f"Success! Multigamble is now at {dat['multigamble']}.", ephemeral=True)

    async def interaction_check(self, interaction: discord.Interaction) -> bool: # only allow sender to make decisions
        if interaction.user != self.start_interaction.user:
            await interaction.response.send_message("Only the author of the command can perform this action.", ephemeral=True) # yell at the poser
            return False # do not proceed with request
        return True

class BlackjackView(discord.ui.View):
    def __init__(self, wager, bot, start_interaction):
        super().__init__()
        self.wager = wager
        self.bot = bot
        self.start_interaction = start_interaction
        self.blackjack = BlackjackGame(self.bot, start_interaction.guild.id, start_interaction.user.id, wager)

    async def disable_if_over(self, msg): # disable buttons if game is over
        msg = msg.resource if hasattr(msg, "resource") else msg
        if(self.blackjack.game_over or self.blackjack.score()[0] > 21):
            for child in self.children:
                child.disabled=True
            msg = await msg.edit(view=self)
            msg = msg.resource if hasattr(msg, "resource") else msg

    @discord.ui.button(label="Hit", style=discord.ButtonStyle.red) # first button, equiv. to hitting in blackjack
    async def hit(self, interaction: discord.Interaction, button: discord.ui.Button):
        economy = self.bot.get_cog("Economy")
        economy.store_balance(interaction.user.id, economy.retrieve_balance(interaction.user.id, interaction.guild.id)+self.blackjack.calculate_player_step("hit"), interaction.guild.id) # calculate hit and balance storing
        msg = await interaction.response.edit_message(embed=__class__.make_blackjack_embed(interaction, self.blackjack)) # edit embed to add the card
        await self.disable_if_over(msg)
        msg = msg.resource if hasattr(msg, "resource") else msg
        if(self.blackjack.player_done): # only runs if player busted 
            await msg.edit(embed=__class__.make_blackjack_embed(interaction, self.blackjack, phase=1, show_winner=True)) # show winner and dealer's cards
            await self.disable_if_over(msg) # disable buttons
            return

    @discord.ui.button(label="Stand", style=discord.ButtonStyle.green) # second button, equiv. to standing in blackjack
    async def stand(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.blackjack.calculate_player_step("stand")
        economy = self.bot.get_cog("Economy")
        msg = await interaction.response.edit_message(embed=__class__.make_blackjack_embed(interaction, self.blackjack, phase=1)) # show dealer cards
        await self.disable_if_over(msg) # disable buttons since player has finished hitting
        while 1: # dealer hitting until >=17 loop
            await asyncio.sleep(1) # wait 1 second between hits for showcasing purposes. this is done before the rest of the loop to allow time for player to see the dealer's original 2 cards
            if(self.blackjack.player_done and self.blackjack.dealer_done): # if both sides are done
                msg = msg.resource if hasattr(msg, "resource") else msg # deliberate between 2 classes that get mixed up somehow
                await msg.edit(embed=__class__.make_blackjack_embed(interaction, self.blackjack, phase=1, show_winner=True)) # show winner and finished cards
                economy.store_balance(interaction.user.id, economy.retrieve_balance(interaction.user.id, interaction.guild.id)+self.blackjack.player_won(), interaction.guild.id) # store balance plus winnings amount 
                await self.disable_if_over(msg) # disable buttons
                return # exit early to not draw another card
            msg = msg.resource if hasattr(msg, "resource") else msg
            self.blackjack.calculate_dealer_step() # deliberate between dealer hitting and standing
            msg = await msg.edit(embed=__class__.make_blackjack_embed(interaction, self.blackjack, phase=1)) # show dealer's newly-drawn card
            msg = msg.resource if hasattr(msg, "resource") else msg

    @discord.ui.button(label="Double Down", style=discord.ButtonStyle.blurple) # third button, equiv. to doubling down (i.e. doubling bet, hitting once, and standing) in blackjack
    async def doubledown(self, interaction: discord.Interaction, button: discord.ui.Button):
        economy = self.bot.get_cog("Economy")
        economy.store_balance(interaction.user.id, economy.retrieve_balance(interaction.user.id, interaction.guild.id)+self.blackjack.calculate_player_step("doubledown"), interaction.guild.id) # withdraw one more initial bet worth of money
        msg = await interaction.response.edit_message(embed=__class__.make_blackjack_embed(interaction, self.blackjack, phase=1)) # equivalent from now on to the stand loop
        await self.disable_if_over(msg)
        while 1:
            await asyncio.sleep(1)
            if(self.blackjack.player_done and self.blackjack.dealer_done):
                msg = msg.resource if hasattr(msg, "resource") else msg
                await msg.edit(embed=__class__.make_blackjack_embed(interaction, self.blackjack, phase=1, show_winner=True))
                economy.store_balance(interaction.user.id, economy.retrieve_balance(interaction.user.id, interaction.guild.id)+self.blackjack.player_won(), interaction.guild.id)
                await self.disable_if_over(msg)
                return
            msg = msg.resource if hasattr(msg, "resource") else msg
            self.blackjack.calculate_dealer_step()
            msg = await msg.edit(embed=__class__.make_blackjack_embed(interaction, self.blackjack, phase=1))
            msg = msg.resource if hasattr(msg, "resource") else msg
    
    @discord.ui.button(label="Forfeit", style=discord.ButtonStyle.gray) # fourth button, equiv. to forfeiting (i.e. automatically losing and getting some of your bet back) in blackjack
    async def forfeit(self, interaction: discord.Interaction, button: discord.ui.Button):
        economy = self.bot.get_cog("Economy")
        economy.store_balance(interaction.user.id, economy.retrieve_balance(interaction.user.id, interaction.guild.id)+self.blackjack.calculate_player_step("forfeit"), interaction.guild.id)
        self.blackjack.forfeit = True # mark as forfeited
        self.blackjack.game_over = True # mark game as ended
        msg = await interaction.response.edit_message(embed=__class__.make_blackjack_embed(interaction, self.blackjack, phase=1, show_winner=True, forfeit=True)) # show forfeit message and dealer cards
        await self.disable_if_over(msg) # remove buttons

    async def interaction_check(self, interaction: discord.Interaction) -> bool: # only allow better to make decisions, auto-applies to all button-decorated methods
        if interaction.user != self.start_interaction.user:
            await interaction.response.send_message("Only the author of the command can perform this action.", ephemeral=True) # yell at the poser
            return False # do not proceed with request
        return True 

    @staticmethod
    def make_blackjack_embed(interaction, blackjack, phase=0, show_winner=False, forfeit=False): # make the base embed without buttons
        embed = discord.Embed(title="Blackjack")
        player_score, dealer_score = blackjack.score()
        name_player, value_player, name_dealer, value_dealer = [ # phase 0 does not show dealer's 2nd card, phase 1 shows dealer cards
            (f"{interaction.user.name}'s hand ({player_score})", "`"+"` `".join([card.render() for card in blackjack.player_hand])+"`", f"KateBot's hand ({blackjack.dealer_hand[0].score}+?)", "`"+blackjack.dealer_hand[0].render()+"` `??`"),
            (f"{interaction.user.name}'s hand ({player_score})", "`"+"` `".join([card.render() for card in blackjack.player_hand])+"`", f"KateBot's hand ({dealer_score})", "`"+"` `".join([card.render() for card in blackjack.dealer_hand])+"`"),
        ][phase]

        embed.add_field(name=name_player, value=value_player, inline=False)
        embed.add_field(name=name_dealer, value=value_dealer, inline=False)

        if show_winner: # show winner and logic behind their win if requested
            embed.add_field(name=blackjack.winner(interaction.user.name), value="", inline=False)

        return embed
class Card: # individual card for a deck
    SUIT_LOGO_MAP = {"S": "♠", "H": "♥", "C": "♣", "D": "♦"} # map suit letter to the unicode character for BlackjackView.make_blackjack_embed
    SUIT_UID_MAP = {"S": 0, "H": 13, "C": 26, "D": 39} # shift amount so that there is 1 uid per card
    RANK_SCORE_MAP = {"2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8, "9": 9, "10": 10, "J": 10, "Q": 10, "K": 10, "A": 11} # scoring rubric for cards. aces have special rules which are handled in BlackjackGame.score_hand
    RANK_UID_MAP = {"2": 0, "3": 1, "4": 2, "5": 3, "6": 4, "7": 5, "8": 6, "9": 7, "10": 8, "J": 9, "Q": 10, "K": 11, "A": 12} # map card to uuid
    SUITS = list("SHCD") # all suit types, by their first letter 
    RANKS = list("23456789")+["10","J","Q","K","A"] # card ranks
    def __init__(self, suit, rank): # suit is any of SUITS, rank is any of RANKS
        self.suit = suit
        self.rank = rank
        self.score = self.RANK_SCORE_MAP[rank] # get this card's score, determined by its rank
        self.uid = self.SUIT_UID_MAP[suit]+self.RANK_UID_MAP[rank] # get card's unique id (uid)
    def render(self): # printable string for the card
        return self.SUIT_LOGO_MAP[self.suit]+self.rank # e.g. ♠10 for 10 of spades
    @staticmethod
    def from_uid(uid): # convert uid to its corresponding card
        rank_id = uid % 13
        suit_id = uid // 13
        return Card(Card.SUITS[suit_id], Card.RANKS[rank_id])

class Deck: # full deck of cards
    def __init__(self):
        self.deck = []
        for uid in range(52): # create full deck of cards by uid from 0 to 51. not shuffled by default!
            self.deck.append(Card.from_uid(uid))
    def shuffle(self): # shuffle the 52 cards into random order
        self.deck = random.sample(self.deck, 52) # done via random.sample with the whole deck (length of 52) 
        return self # return self so that methods can be stacked like Deck().shuffle().draw(n=5)
    def draw(self, n=1): # draw n cards from the end of the deck
        drawn = self.deck[-n:]
        self.deck = self.deck[:-n]
        return drawn

class BlackjackGame: # blackjack game logic
    def __init__(self, bot, guild_id, user_id, wager=1):
        # basic storing
        self.bot = bot
        self.guild_id = guild_id
        self.user_id = user_id
        self.wager = wager
        # default values
        self.deck = Deck().shuffle() # create shuffled deck
        self.player_hand = self.deck.draw(2) # 2 cards for the player
        self.dealer_hand = self.deck.draw(2) # 2 cards (the second of which is hidden) for the dealer
        self.player_done, self.dealer_done, self.game_over, self.forfeit = False, False, False, False
    def is_player_done(self): # determine if player is done by force or by option
        return self.score()[0] > 21 or self.player_done
    def is_dealer_done(self): # determine if dealer must be done drawing
        return self.score()[1] >= 17
    @staticmethod
    def score_hand(hand):
        # handle aces being 11 by default but 1 if 11 goes over 21
        score = sum([card.score for card in hand if card.rank != "A"])
        aces = [11 for card in hand if card.rank == "A"]
        i = 0
        while score + sum(aces) > 21 and len(aces) > 0 and i < len(aces):
            aces[i] = 1
            i+=1
        return score+sum(aces)
    def score(self): # score both hands in a tuple as (player_score, dealer_score)
        return __class__.score_hand(self.player_hand), __class__.score_hand(self.dealer_hand)
    def winner(self, player_name): # get winner explanation
        player_score, dealer_score = self.score()
        if(self.player_done and self.dealer_done):
            self.game_over = True
        if(self.forfeit):
            return f"KateBot won ({player_name} forfeited)"
        if(player_score > 21):
            return f"KateBot won ({player_name} busted)"
        if(player_score == 21 and dealer_score < 21):
            return f"{player_name} won (21)"
        if(dealer_score < player_score):
            return f"{player_name} won (higher score)"
        if(dealer_score > 21):
            return f"{player_name} won (KateBot busted)"
        if(dealer_score > player_score):
            return f"KateBot won (higher score)"
        return "Tie (same scores)"
    def player_won(self): # calculate player profit
        payout_mults = self.bot.get_cog("Economy").retrieve_payout_mults(self.guild_id)
        player_score, dealer_score = self.score() 
        if(self.forfeit):
            return payout_mults["forfeit"]*self.wager # default wager/2
        if(player_score > 21):
            return 0
        if(player_score == 21):
            return payout_mults["blackjack"]*self.wager # default wager*2
        if(dealer_score > 21 or dealer_score < player_score):
            return payout_mults["win"]*self.wager # default wager*1.5
        if(dealer_score > player_score):
            return 0
        return self.wager
    def calculate_dealer_step(self): # draw if <17, stand/mark as done if >=17
        if(self.score()[1] < 17):
            self.dealer_hand.append(*self.deck.draw(1))
            return
        self.dealer_done = True
    def calculate_player_step(self, move="hit"): # accepts any of ["hit", "stand", "doubledown"]
        if(move == "hit"):
            self.player_hand.append(*self.deck.draw(1))
            if(self.score()[0] > 21):
                self.player_done = True
            return 0 
        if(move == "stand"):
            self.player_done = True
            return 0
        if(move == "doubledown"):
            self.wager *= 2
            self.player_hand.append(*self.deck.draw(1))
            self.player_done = True
            return -self.wager
        if(move == "forfeit"):
            self.player_done = True
            self.forfeit = True
            self.dealer_done = True
            return self.bot.get_cog("Economy").retrieve_payout_mults(self.guild_id)["forfeit"]*self.wager

async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Economy(bot))
    await bot.add_cog(RegularActivities(bot))
    await bot.add_cog(Gambling(bot))

