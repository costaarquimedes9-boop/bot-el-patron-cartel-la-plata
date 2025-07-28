import os
import aiohttp

async def baixar_imagem(url, nome_arquivo):
    if not os.path.exists("imagens"):
        os.makedirs("imagens")
    caminho = f"imagens/{nome_arquivo}"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status == 200:
                with open(caminho, "wb") as f:
                    f.write(await resp.read())
    return caminho
