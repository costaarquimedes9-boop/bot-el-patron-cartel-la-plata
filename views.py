
import discord
from discord.ui import View, Button
from coleta import FarmModal
from config import ID_MARCADOR, CATEGORIA_FARM_ID
from farmview import FarmView

class FarmView(View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Abrir Formulário de Coleta", style=discord.ButtonStyle.primary, custom_id="botao_farm")
    async def open_modal(self, interaction: discord.Interaction, button: Button):
        await interaction.response.send_modal(FarmModal())

async def enviar_botao_se_necessario(canal: discord.TextChannel, bot_user):
    if canal.category_id != CATEGORIA_FARM_ID:
        return
    try:
        async for msg in canal.history(limit=50):
            if msg.author == bot_user and msg.embeds and ID_MARCADOR in msg.content:
                return
        embed = discord.Embed(
            title="Entrega do Farm Semanal",
            description="Clique no botão abaixo para entregar seu farm.",
            color=0x9575AD
        )
        await canal.send(content=ID_MARCADOR, embed=embed, view=FarmView())
    except discord.Forbidden:
        print(f"⚠️ Sem permissão para enviar mensagem em: {canal.name}")
