import discord
from discord.ext import commands
from config import TOKEN, CATEGORIA_FARM_ID, ID_MARCADOR
from farmview import enviar_botao_se_necessario, FarmView
from registro import enviar_botao_registro, RegistroView
import asyncio

CANAL_REGISTRO_ID = 1398335765309558905
CANAL_LOG_ID = 1398355829476032647

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True

bot = commands.Bot(command_prefix="/", intents=intents)

@bot.event
async def on_ready():
    print(f"✅ Bot conectado como {bot.user}")

    bot.add_view(RegistroView())
    bot.add_view(FarmView())

    await enviar_botao_registro(bot)

    for guild in bot.guilds:
        for canal in guild.text_channels:
            if canal.category_id == CATEGORIA_FARM_ID:
                await enviar_botao_se_necessario(canal, bot.user)

    try:
        synced = await bot.tree.sync()
        print(f"🔁 Comando de barra sincronizado: {len(synced)} comandos")
    except Exception as e:
        print(f"❌ Erro ao sincronizar comandos: {e}")

@bot.event
async def on_guild_channel_create(canal):
    if isinstance(canal, discord.TextChannel) and canal.category_id == CATEGORIA_FARM_ID:
        await enviar_botao_se_necessario(canal, bot.user)

@bot.event
async def on_message_delete(msg):
    if msg.author == bot.user and ID_MARCADOR in msg.content:
        await enviar_botao_se_necessario(msg.channel, bot.user)

@bot.event
async def on_member_join(member):
    canal_registro = member.guild.get_channel(CANAL_REGISTRO_ID)
    if canal_registro:
        try:
            await member.send(
                f"👋 Seja bem-vindo ao servidor, {member.display_name}!"
                f"Por favor, vá até o canal <#{canal_registro.id}> e clique no botão para se registrar no cartel."
            )
        except discord.Forbidden:
            print(f"⚠️ Não foi possível enviar DM para {member.display_name}.")

@bot.event
async def on_member_remove(member):
    guild = member.guild
    canal_log = guild.get_channel(CANAL_LOG_ID)

    if canal_log:
        embed = discord.Embed(
            title="🚪 Membro Saiu do Servidor",
            description=f"{member.mention} (`{member}`) saiu do servidor.",
            color=discord.Color.dark_gray()
        )
        embed.set_footer(text=f"ID: {member.id}")
        await canal_log.send(embed=embed)

    for canal in guild.text_channels:
        if canal.category_id == CATEGORIA_FARM_ID and canal.topic and str(member.id) in canal.topic:
            try:
                await canal.delete(reason="Usuário saiu do servidor")
                if canal_log:
                    await canal_log.send(f"🗑️ Canal `{canal.name}` foi deletado pois {member.mention} saiu.")
            except discord.Forbidden:
                if canal_log:
                    await canal_log.send(f"⚠️ Não consegui deletar o canal `{canal.name}` de {member.mention}.")

@bot.command()
async def farm(ctx):
    await enviar_botao_se_necessario(ctx.channel, bot.user)

async def setup():
    await bot.load_extension("falar_cog")
    await bot.load_extension("pedido")  # ← Adicionada a linha para carregar o pedido.py

asyncio.run(setup())
bot.run(TOKEN)
