import discord
from discord.ui import Modal, TextInput, View, Button
from config import CARGO_ID, ID_MARCADOR, CATEGORIA_FARM_ID
from datetime import datetime
from utils import baixar_imagem

class FarmModal(Modal, title="Coleta de Materiais"):
    casca = TextInput(label="Alumínio", placeholder="Digite o número de alumínio...", required=True)
    cobre = TextInput(label="Cobre", placeholder="Digite o número de cobre...", required=True)
    plastico = TextInput(label="Embalagem Plástica", placeholder="Digite o número de embalagens plásticas...", required=True)
    folha = TextInput(label="Ferro", placeholder="Digite o número de ferro...", required=True)
    seda = TextInput(label="Titânio", placeholder="Digite o número de titânio...", required=True)

    async def on_submit(self, interaction: discord.Interaction):
        mensagens_para_apagar = [interaction.message]
        try:
            valores = {
                "Alumínio": int(self.casca.value),
                "Cobre": int(self.cobre.value),
                "Embalagem Plástica": int(self.plastico.value),
                "Ferro": int(self.folha.value),
                "Titânio": int(self.seda.value),
            }
        except ValueError:
            await interaction.response.send_message("❌ Todos os valores devem ser inteiros.", ephemeral=True)
            return

        await interaction.response.send_message("✅ Valores recebidos! Agora envie um print (imagem).", ephemeral=True)

        def check_img(msg):
            return msg.author == interaction.user and msg.channel == interaction.channel and msg.attachments

        try:
            img_msg = await interaction.client.wait_for("message", check=check_img, timeout=120)
            imagem_url = img_msg.attachments[0].url
            mensagens_para_apagar.append(img_msg)

            data_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            nome_arquivo = f"{interaction.user.id}_{data_str}.png"
            caminho_salvo = await baixar_imagem(imagem_url, nome_arquivo)

        except:
            await interaction.followup.send("⏰ Tempo esgotado para enviar a imagem. Operação cancelada.", ephemeral=True)
            return

        apelido = interaction.user.nick or interaction.user.name
        if apelido.startswith("『 M 』"):
            apelido_limpo = apelido.replace("『 M 』", "").strip()
        else:
            apelido_limpo = apelido.strip()

        nome_canal_esperado = apelido_limpo.lower().replace(" ", "-")
        if interaction.channel.name != nome_canal_esperado:
            try:
                await interaction.channel.edit(name=nome_canal_esperado)
            except discord.Forbidden:
                await interaction.followup.send("⚠️ Não consegui renomear o canal. Permissões insuficientes.", ephemeral=True)

        cargo = interaction.guild.get_role(CARGO_ID)
        embed = discord.Embed(title="📦 Coleta de Materiais", description=f"{interaction.user.mention} enviou os seguintes dados:", color=0x9575AD)
        for item, valor in valores.items():
            embed.add_field(name=item, value=str(valor), inline=True)

        embed.set_image(url=imagem_url)
        embed.set_footer(text=f"Enviado por {interaction.user.name}", icon_url=interaction.user.display_avatar.url if interaction.user.display_avatar else None)

        mensagem_embed = await interaction.channel.send(content=f"{interaction.user.mention}", embed=embed)
        from coleta import AvaliacaoView
        await mensagem_embed.edit(view=AvaliacaoView(mensagem_embed, embed, interaction.user))
        await interaction.channel.delete_messages(mensagens_para_apagar)
        await interaction.channel.send("✅ Dados enviados com sucesso! As mensagens anteriores foram apagadas.", delete_after=10)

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
        embed = discord.Embed(title="Entrega do Farm Semanal", description="Clique no botão abaixo para entregar seu farm.", color=0x9575AD)
        await canal.send(content=ID_MARCADOR, embed=embed, view=FarmView())
    except discord.Forbidden:
        print(f"⚠️ Sem permissão para enviar mensagem em: {canal.name}")
