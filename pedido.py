import discord
from discord.ext import commands

CANAL_PEDIDO_ID = 1398743785298727002
CARGOS_AUTORIZADOS = ["Administrador", "B1", "B2", "B3", "Gerente"]

PRECOS_FAMILIA = {
    "7.62mm (Fuzil)": 250,
    "CBC12 (Doze)": 250,
    "9mm (Sub)": 150,
    "5mm (Pistola)": 120
}

PRECO_PISTA = {
    "9mm (Sub)": 180,
    "5mm (Pistola)": 150
}

COMISSAO_PERCENTUAL = 0.20

# -------------------- ETAPA 1: MODAL DO PEDIDO --------------------

class PedidoModal(discord.ui.Modal, title="Pedidos Cartel Lá Plata"):
    cliente = discord.ui.TextInput(label="Cliente", placeholder="Nome do cliente...", required=True)
    fuzil = discord.ui.TextInput(label="7.62mm (Fuzil)", placeholder="Quantidade de munição...", required=False)
    doze = discord.ui.TextInput(label="CBC12 (Doze)", placeholder="Quantidade de munição...", required=False)
    sub = discord.ui.TextInput(label="9mm (Sub)", placeholder="Quantidade de munição...", required=False)
    pistola = discord.ui.TextInput(label="5mm (Pistola)", placeholder="Quantidade de munição...", required=False)

    def __init__(self, bot: commands.Bot):
        super().__init__()
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction):
        if not any([self.fuzil.value.strip(), self.doze.value.strip(), self.sub.value.strip(), self.pistola.value.strip()]):
            await interaction.response.send_message("❌ Você precisa preencher pelo menos um tipo de munição.", ephemeral=True)
            return

        dados = {
            "7.62mm (Fuzil)": self.fuzil.value.strip(),
            "CBC12 (Doze)": self.doze.value.strip(),
            "9mm (Sub)": self.sub.value.strip(),
            "5mm (Pistola)": self.pistola.value.strip()
        }

        view = TipoParceriaView(
            cliente=self.cliente.value.strip(),
            dados=dados,
            bot=self.bot,
            user=interaction.user
        )

        await interaction.channel.send(content="Selecione o tipo de pedido:", view=view)
        await interaction.response.send_message("✅ Formulário enviado com sucesso. Aguarde confirmação.", ephemeral=True)

# -------------------- ETAPA 2: SELECIONAR PARCERIA --------------------

class TipoParceriaView(discord.ui.View):
    def __init__(self, cliente, dados, bot, user):
        super().__init__(timeout=60)
        self.cliente = cliente
        self.dados = dados
        self.bot = bot
        self.user = user

    @discord.ui.select(
        placeholder="Escolha o tipo de pedido...",
        options=[
            discord.SelectOption(label="Família", value="familia"),
            discord.SelectOption(label="Pista", value="pista")
        ]
    )
    async def select_callback(self, interaction: discord.Interaction, select: discord.ui.Select):
        escolha = select.values[0]

        if escolha == "familia":
            await interaction.response.send_message(
                "Selecione agora se é com ou sem parceria dentro da Família:",
                view=SubParceriaView(self.cliente, self.dados, self.bot, self.user),
                ephemeral=False
            )
        else:
            await interaction.response.send_modal(EntregaModal(tipo="pista", cliente=self.cliente, dados=self.dados, bot=self.bot, user=self.user))
            await interaction.message.delete()

class SubParceriaView(discord.ui.View):
    def __init__(self, cliente, dados, bot, user):
        super().__init__(timeout=60)
        self.cliente = cliente
        self.dados = dados
        self.bot = bot
        self.user = user

    @discord.ui.select(
        placeholder="Com ou Sem Parceria na Família?",
        options=[
            discord.SelectOption(label="Com Parceria", value="com"),
            discord.SelectOption(label="Sem Parceria", value="sem")
        ]
    )
    async def select_callback(self, interaction: discord.Interaction, select: discord.ui.Select):
        await interaction.response.send_modal(EntregaModal(tipo=select.values[0], cliente=self.cliente, dados=self.dados, bot=self.bot, user=self.user))
        await interaction.message.delete()

# -------------------- ETAPA 3: MODAL DE ENTREGA --------------------

class EntregaModal(discord.ui.Modal, title="Previsão de Entrega"):
    entrega = discord.ui.TextInput(label="Previsão de Entrega", placeholder="Ex: 31/07/2025", required=True)

    def __init__(self, tipo, cliente, dados, bot, user):
        super().__init__()
        self.tipo = tipo
        self.cliente = cliente
        self.dados = dados
        self.bot = bot
        self.user = user

    async def on_submit(self, interaction: discord.Interaction):
        await processar_pedido(interaction, self.tipo, self.cliente, self.dados, self.bot, self.user, self.entrega.value)

# -------------------- PROCESSAMENTO DO PEDIDO --------------------

async def processar_pedido(interaction, tipo, cliente, dados, bot, user, entrega):
    canal = bot.get_channel(CANAL_PEDIDO_ID)
    if not canal:
        await interaction.response.send_message("❌ Canal de pedido não encontrado.", ephemeral=True)
        return

    await interaction.response.defer()

    try:
        async for msg in canal.history(limit=100):
            if msg.pinned:
                continue
            if not msg.embeds or msg.embeds[0].title != "Pedido de munição":
                await msg.delete()
    except Exception as e:
        print(f"Erro ao limpar mensagens: {e}")

    total = 0
    campos_validos = {}

    precos = PRECOS_FAMILIA if tipo in ["com", "sem"] else PRECO_PISTA

    for item, valor in dados.items():
        if not valor:
            continue
        try:
            qtd = int(valor)
            if item not in precos:
                await interaction.followup.send(f"❌ A munição **{item}** não está disponível para este tipo de pedido.", ephemeral=True)
                return
            subtotal = precos[item] * qtd
            campos_validos[item] = (qtd, subtotal)
            total += subtotal
        except ValueError:
            await interaction.followup.send(f"❌ Quantidade inválida para {item}.", ephemeral=True)
            return

    desconto = total * 0.05 if tipo == "com" else 0
    total_com_desconto = total - desconto
    comissao = total_com_desconto * COMISSAO_PERCENTUAL

    descricao_tipo = {
        "com": "Família (Com Parceria)",
        "sem": "Família (Sem Parceria)",
        "pista": "Pista"
    }.get(tipo, "Desconhecido")

    embed = discord.Embed(
        title="Pedido de munição",
        description=f"**Tipo de Pedido:** {descricao_tipo}",
        color=discord.Color(0x9575AD)
    )
    embed.add_field(name="👤 Cliente", value=cliente, inline=False)

    for nome, (qtd, subtotal) in campos_validos.items():
        embed.add_field(
            name=nome,
            value=f"{qtd} munições = R${subtotal:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
            inline=False
        )

    if desconto > 0:
        embed.add_field(name="🎁 Desconto Parceria (5%)", value=f"-R${desconto:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."), inline=False)

    embed.add_field(name="💵 Valor Total do Pedido", value=f"R${total_com_desconto:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."), inline=False)
    embed.add_field(name="💸 Comissão do Vendedor (20%)", value=f"R${comissao:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."), inline=False)
    embed.add_field(name="📅 Previsão de Entrega", value=entrega or "Não informada", inline=False)
    embed.set_footer(text=f"Pedido feito por {user.display_name}")

    await canal.send(embed=embed)
    await canal.send(embed=discord.Embed(
        title="📦 Fazer outro pedido",
        description="Clique no botão abaixo para abrir novamente o formulário.",
        color=discord.Color.blurple()
    ), view=PedidoView(bot))

    try:
        await interaction.message.delete()
    except:
        pass

# -------------------- BOTÃO PARA ABRIR FORMULÁRIO --------------------

class PedidoView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="📦 Fazer Pedido de Munição", style=discord.ButtonStyle.primary, custom_id="botao_pedido")
    async def open_modal(self, interaction: discord.Interaction, button: discord.ui.Button):
        cargos = [role.name for role in interaction.user.roles]
        if not any(cargo in CARGOS_AUTORIZADOS for cargo in cargos):
            await interaction.response.send_message("❌ Você não tem permissão para fazer um pedido.", ephemeral=True)
            return
        await interaction.response.send_modal(PedidoModal(self.bot))

# -------------------- COG PRINCIPAL --------------------

class Pedido(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        canal = self.bot.get_channel(CANAL_PEDIDO_ID)
        if canal:
            async for msg in canal.history(limit=50):
                if msg.author == self.bot.user and msg.components:
                    return
            embed = discord.Embed(
                title="📦 Pedidos de Munição",
                description="Clique no botão abaixo para solicitar um pedido de munição.",
                color=discord.Color.blue()
            )
            await canal.send(embed=embed, view=PedidoView(self.bot))

async def setup(bot):
    await bot.add_cog(Pedido(bot))
