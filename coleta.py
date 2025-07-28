import discord
from discord.ui import View, Button
from config import CARGO_ID
from farmview import FarmView  # Agora importamos FarmView e FarmModal de farmview

class AvaliacaoView(View):
    def __init__(self, mensagem_embed, embed, interaction_user):
        super().__init__(timeout=None)
        self.mensagem_embed = mensagem_embed
        self.embed = embed
        self.interaction_user = interaction_user

    async def interaction_check(self, interaction_botao: discord.Interaction) -> bool:
        cargos = [r.name for r in interaction_botao.user.roles]
        if any(cargo in cargos for cargo in ["Administrador", "Gerente", "B1", "B2", "B3"]):
            return True
        await interaction_botao.response.send_message("❌ Você não tem permissão para usar esses botões.", ephemeral=True)
        return False

    @discord.ui.button(label="✅ Aprovado", style=discord.ButtonStyle.success)
    async def aprovado(self, interaction_botao: discord.Interaction, button: Button):
        self.embed.color = discord.Color.green()
        self.embed.title = "📦 Coleta Aprovada"
        self.embed.add_field(name="Status", value="✅ Aprovado", inline=False)
        await self.mensagem_embed.edit(embed=self.embed, view=None)
        await interaction_botao.response.send_message("✅ Coleta aprovada com sucesso.", ephemeral=True)
        await self.interaction_user.send("✅ Sua coleta foi **aprovada** com sucesso!")
        await interaction_botao.channel.send(view=FarmView())

    @discord.ui.button(label="⏳ Aguardando", style=discord.ButtonStyle.secondary)
    async def aguardando(self, interaction_botao: discord.Interaction, button: Button):
        self.embed.color = discord.Color.greyple()
        self.embed.title = "📦 Coleta Aguardando Avaliação"
        self.embed.add_field(name="Status", value="⏳ Aguardando", inline=False)
        await self.mensagem_embed.edit(embed=self.embed, view=None)
        await interaction_botao.response.send_message("⏳ Status definido como aguardando.", ephemeral=True)
        await self.interaction_user.send("⏳ Sua coleta está **aguardando** avaliação.")

    @discord.ui.button(label="❌ Reprovado", style=discord.ButtonStyle.danger)
    async def reprovado(self, interaction_botao: discord.Interaction, button: Button):
        self.embed.color = discord.Color.red()
        self.embed.title = "📦 Coleta Reprovada"
        self.embed.add_field(name="Status", value="❌ Reprovado", inline=False)
        await self.mensagem_embed.edit(embed=self.embed, view=None)
        await interaction_botao.response.send_message("❌ Coleta reprovada.", ephemeral=True)
        await self.interaction_user.send("❌ Sua coleta foi **reprovada**. Verifique o print enviado e tente novamente.")
        await interaction_botao.channel.send(view=FarmView())
