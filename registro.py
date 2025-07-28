import discord
from discord.ui import Modal, TextInput, View, Button
from config import CATEGORIA_FARM_ID
import asyncio

CANAL_AVALIACAO_ID = 1398355829476032647
CARGOS_AUTORIZADOS = ["administrador", "b1", "b2", "b3"]
CARGO_MEMBRO_NOME = "membro"

class RegistroModal(Modal, title="Registro Cartel Lá Plata"):
    nome_ingame = TextInput(label="Nome", placeholder="Ex: JoãoR34", required=True)
    passaporte = TextInput(label="Passaporte", placeholder="Ex: 3245", required=True)
    telefone = TextInput(label="Telefone", placeholder="Ex: 99342", required=True)
    recrutador = TextInput(label="Quem recrutou?", placeholder="Digite o nome do recrutador", required=True)

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild
        nome_ingame = self.nome_ingame.value.strip()
        passaporte = self.passaporte.value.strip()

        apelido_formatado = f"『 M 』{nome_ingame} | {passaporte}"
        nome_canal = f"{nome_ingame}-{passaporte}".lower().replace(" ", "-")

        embed = discord.Embed(
            title="📋 Registro Pendente",
            description=f"{interaction.user.mention} enviou os seguintes dados para registro:",
            color=0x9575AD
        )
        embed.add_field(name="👤 Nome In-Game", value=nome_ingame, inline=False)
        embed.add_field(name="🪪 Passaporte", value=passaporte, inline=False)
        embed.add_field(name="📞 Telefone", value=self.telefone.value.strip(), inline=False)
        embed.add_field(name="👥 Recrutador", value=self.recrutador.value.strip(), inline=False)
        avatar_url = interaction.user.avatar.url if interaction.user.avatar else interaction.user.default_avatar.url
        embed.set_footer(text=f"ID: {interaction.user.id}", icon_url=avatar_url)

        try:
            await interaction.user.edit(nick=apelido_formatado)
        except discord.Forbidden:
            await interaction.response.send_message("⚠️ Não foi possível editar o apelido.", ephemeral=True)
            return

        canal_avaliacao = guild.get_channel(CANAL_AVALIACAO_ID)
        mensagem = await canal_avaliacao.send(content=interaction.user.mention, embed=embed)

        class AvaliacaoRegistroView(View):
            def __init__(self):
                super().__init__(timeout=None)

            async def interaction_check(self, inter: discord.Interaction) -> bool:
                cargos = [r.name.lower() for r in inter.user.roles]
                if any(cargo in cargos for cargo in CARGOS_AUTORIZADOS):
                    return True
                await inter.response.send_message("❌ Você não tem permissão para usar esses botões.", ephemeral=True)
                return False

            @discord.ui.button(label="✅ Aprovar", style=discord.ButtonStyle.success)
            async def aprovar(self, inter: discord.Interaction, button: Button):
                try:
                    await interaction.user.edit(nick=apelido_formatado)
                except discord.Forbidden:
                    await inter.response.send_message("⚠️ Não foi possível editar o apelido.", ephemeral=True)

                cargo_membro = discord.utils.find(lambda r: r.name.lower() == CARGO_MEMBRO_NOME.lower(), guild.roles)
                if cargo_membro:
                    try:
                        await interaction.user.add_roles(cargo_membro)
                    except discord.Forbidden:
                        await inter.response.send_message("⚠️ Permissão insuficiente para aplicar o cargo 'Membro'.", ephemeral=True)
                else:
                    await inter.response.send_message("⚠️ Cargo 'Membro' não encontrado no servidor.", ephemeral=True)

                categoria = guild.get_channel(CATEGORIA_FARM_ID)

                # Permissões personalizadas
                overwrites = {
                    guild.default_role: discord.PermissionOverwrite(view_channel=False),
                    interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True)
                }

                for role in guild.roles:
                    if role.name.lower() in CARGOS_AUTORIZADOS or role.name.lower() == "gerente":
                        overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True)

                canal = await guild.create_text_channel(
                    nome_canal,
                    category=categoria,
                    overwrites=overwrites,
                    topic=f"Canal de farm de {nome_ingame} | ID: {interaction.user.id}"
                )

                embed.color = discord.Color.green()
                embed.title = "📋 Registro Aprovado"
                embed.add_field(name="Status", value="✅ Aprovado", inline=False)
                await mensagem.edit(embed=embed, view=None)
                await mensagem.add_reaction("✅")

                await canal.send(f"{interaction.user.mention}, bem-vindo ao canal do seu farm.")
                await inter.response.send_message("✅ Registro aprovado com sucesso.", ephemeral=True)
                await interaction.user.send("✅ Seu registro foi aprovado! Um canal foi criado e você recebeu o cargo de membro.")

            @discord.ui.button(label="❌ Reprovar", style=discord.ButtonStyle.danger)
            async def reprovar(self, inter: discord.Interaction, button: Button):
                embed.color = discord.Color.red()
                embed.title = "📋 Registro Reprovado"
                embed.add_field(name="Status", value="❌ Reprovado", inline=False)
                await mensagem.edit(embed=embed, view=None)
                await mensagem.add_reaction("❌")

                await inter.response.send_message("❌ Registro reprovado.", ephemeral=True)
                await interaction.user.send("❌ Seu registro foi reprovado. Verifique os dados com quem te recrutou.")

                await asyncio.sleep(60)
                try:
                    await mensagem.delete()
                except discord.NotFound:
                    pass

        await mensagem.edit(view=AvaliacaoRegistroView())
        await interaction.response.send_message("✅ Registro enviado com sucesso. Aguarde a aprovação da liderança.", ephemeral=True)

class RegistroView(View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Registrar Novo Membro", style=discord.ButtonStyle.success, custom_id="botao_registro")
    async def open_modal(self, interaction: discord.Interaction, button: Button):
        await interaction.response.send_modal(RegistroModal())

async def enviar_botao_registro(bot):
    canal = bot.get_channel(1398335765309558905)
    if not canal:
        print("❌ Canal de registro não encontrado.")
        return
    try:
        async for msg in canal.history(limit=50):
            if msg.author == bot.user and msg.components:
                return
        embed = discord.Embed(
            title="📘 Registro de Novos Membros",
            description="Clique no botão abaixo para registrar-se no cartel.",
            color=0x9575AD
        )
        await canal.send(embed=embed, view=RegistroView())
    except discord.Forbidden:
        print(f"⚠️ Sem permissão para enviar mensagem no canal de registro.")
