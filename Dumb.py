import os
import discord
import asyncio  # Importa a biblioteca para controle de tempo (Pomodoro)
from discord.ext import commands
from dotenv import load_dotenv

# --- NOVOS IMPORTS ---
import json     # Para salvar e carregar as tarefas
import re       # Para analisar o tempo do !lembrete
import wikipedia # Para o comando !wiki

# --- Configuração Inicial ---

# Carrega as variáveis de ambiente (onde seu token está)
load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')

# Define as intenções (intents)
intents = discord.Intents.default()
intents.message_content = True

# Cria o Bot com um prefixo '!'.
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

# --- NOVO: Configuração da Wikipédia ---
wikipedia.set_lang("pt")  # Define a língua da Wikipédia para Português

# --- NOVO: Constante e Funções para Tarefas ---
TASKS_FILE = "tasks.json"

def load_tasks():
    """Carrega as tarefas do arquivo JSON."""
    if os.path.exists(TASKS_FILE):
        with open(TASKS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {} # Retorna um dicionário vazio se o arquivo não existir

def save_tasks(tasks):
    """Salva o dicionário de tarefas no arquivo JSON."""
    with open(TASKS_FILE, 'w', encoding='utf-8') as f:
        json.dump(tasks, f, indent=4)

# --- NOVO: Função para o Lembrete ---
def parse_time_to_seconds(time_str: str):
    """Converte uma string como '1d10h5m' em segundos."""
    unidades = {'d': 86400, 'h': 3600, 'm': 60, 's': 1}
    segundos = 0
    # Encontra todos os pares de "número + unidade" (ex: "10d", "5h")
    matches = re.findall(r'(\d+)([d|h|m|s])', time_str.lower())
    
    if not matches and time_str.isdigit():
        # Caso o usuário digite apenas um número (assumimos minutos)
        return int(time_str) * 60
        
    for valor, unidade in matches:
        segundos += int(valor) * unidades[unidade]
        
    return segundos if segundos > 0 else None


# --- Eventos do Bot ---

@bot.event
async def on_ready():
    """Aviso no console quando o bot estiver online."""
    print(f'Logado como {bot.user}')


@bot.event
async def on_command_error(ctx, error):
    """Trata erros comuns de comandos."""
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send('Ops! Está faltando um argumento. Verifique o `!help` para ver como usar.')
    elif isinstance(error, commands.BadArgument):
        await ctx.send('Ops! Parece que você usou argumentos errados. Verifique o `!help` para ver como usar.')
    elif isinstance(error, commands.CommandNotFound):
        await ctx.send('Esse comando não existe. Digite `!help` para ver a lista de comandos.')
    else:
        print(f'Erro não tratado: {error}')


# --- Comandos do Bot ---

@bot.command()
async def hello(ctx):
    """Um comando de teste simples."""
    await ctx.send(f'Olá, {ctx.author.mention}!')


@bot.command()
async def help(ctx):
    """Mostra esta mensagem de ajuda."""
    
    embed = discord.Embed(
        title="🧠 Você busca comercimento?",
        description="Aqui estão todos os comandos:",
        color=discord.Color.blue()
    )

    embed.add_field(
        name="!help",
        value="Mostra esta mensagem de ajuda.",
        inline=False
    )
    
    embed.add_field(
        name="!hello",
        value="Eu te dou um 'Olá!' de volta.",
        inline=False
    )
    
    embed.add_field(
        name="!pomodoro [foco] [pausa]",
        value="Inicia um ciclo Pomodoro.\n"
              "**Exemplo:** `!pomodoro` (padrão 25/5 min)\n"
              "**Exemplo:** `!pomodoro 30 10`",
        inline=False
    )
    
    # --- AJUDA ATUALIZADA ---
    
    embed.add_field(
        name="!addtarefa [matéria] [data] [descrição]",
        value="Adiciona uma nova tarefa à lista.\n"
              "**Exemplo:** `!addtarefa Cálculo 20/11 Lista 5`",
        inline=False
    )
    
    embed.add_field(
        name="!listartarefas",
        value="Mostra todas as tarefas pendentes.",
        inline=False
    )
    
    embed.add_field(
        name="!concluir [ID da tarefa]",
        value="Marca uma tarefa como concluída.\n"
              "**Exemplo:** `!concluir 1`",
        inline=False
    )
    
    embed.add_field(
        name="!lembrete [tempo] [mensagem]",
        value="Define um lembrete.\n"
              "**Exemplo:** `!lembrete 1h30m Estudar para prova`\n"
              "**Unidades:** `d` (dias), `h` (horas), `m` (minutos), `s` (segundos)",
        inline=False
    )
    
    embed.add_field(
        name="!wiki [termo]",
        value="Busca um resumo sobre um termo na Wikipédia.\n"
              "**Exemplo:** `!wiki Python`",
        inline=False
    )
    
    embed.set_footer(text="Comacimento!")
    await ctx.send(embed=embed)


@bot.command()
async def pomodoro(ctx, foco: int = 25, pausa: int = 5):
    """Inicia um ciclo Pomodoro."""
    
    if foco <= 0 or pausa <= 0:
        await ctx.send("Por favor, use apenas números positivos para o tempo.")
        return

    try:
        await ctx.send(
            f"🍅 **Ciclo Pomodoro iniciado!**\n"
            f"{ctx.author.mention}, hora de focar por **{foco} minutos**."
        )
        await asyncio.sleep(foco * 60)

        await ctx.send(
            f"☕ **Tempo de foco terminado!**\n"
            f"{ctx.author.mention}, hora de sua pausa de **{pausa} minutos**."
        )
        await asyncio.sleep(pausa * 60)
        
        await ctx.send(
            f"🚀 **Pausa terminada!**\n"
            f"{ctx.author.mention}, hora de voltar ao trabalho!"
        )
    except Exception as e:
        await ctx.send(f"Ocorreu um erro no timer: {e}")


# --- NOVO: Comandos de Tarefas (Feature 1) ---

@bot.command()
async def addtarefa(ctx, materia: str, data: str, *, descricao: str):
    """Adiciona uma tarefa ao arquivo JSON."""
    tasks = load_tasks()
    
    # Usa o ID do servidor (guild) para que as tarefas
    # sejam separadas por servidor.
    server_id = str(ctx.guild.id)
    
    if server_id not in tasks:
        tasks[server_id] = []
        
    # Encontra o próximo ID disponível
    next_id = 1
    if tasks[server_id]:
        next_id = max(task['id'] for task in tasks[server_id]) + 1
        
    nova_tarefa = {
        "id": next_id,
        "materia": materia,
        "data": data,
        "descricao": descricao,
        "concluida": False
    }
    
    tasks[server_id].append(nova_tarefa)
    save_tasks(tasks)
    
    await ctx.send(f"✅ Tarefa **#{next_id}** adicionada: `[{materia} - {data}] {descricao}`")


@bot.command()
async def listartarefas(ctx):
    """Lista todas as tarefas pendentes."""
    tasks = load_tasks()
    server_id = str(ctx.guild.id)
    
    if server_id not in tasks or not tasks[server_id]:
        await ctx.send("Nenhuma tarefa encontrada. Hora de relaxar? 🏖️")
        return

    embed = discord.Embed(
        title=f"📋 Tarefas Pendentes de {ctx.guild.name}",
        color=discord.Color.orange()
    )
    
    tarefas_pendentes = [t for t in tasks[server_id] if not t['concluida']]
    
    if not tarefas_pendentes:
        await ctx.send("Todas as tarefas estão concluídas! 🎉")
        return

    # Monta a lista de tarefas
    for tarefa in tarefas_pendentes:
        embed.add_field(
            name=f"**#{tarefa['id']}: {tarefa['materia']}** (Entrega: {tarefa['data']})",
            value=tarefa['descricao'],
            inline=False
        )
        
    await ctx.send(embed=embed)


@bot.command()
async def concluir(ctx, id_tarefa: int):
    """Marca uma tarefa como concluída."""
    tasks = load_tasks()
    server_id = str(ctx.guild.id)
    
    if server_id not in tasks:
        await ctx.send("Nenhuma tarefa encontrada.")
        return

    tarefa_encontrada = None
    for tarefa in tasks[server_id]:
        if tarefa['id'] == id_tarefa:
            tarefa_encontrada = tarefa
            break
            
    if tarefa_encontrada:
        if tarefa_encontrada['concluida']:
            await ctx.send(f"A tarefa **#{id_tarefa}** já estava concluída.")
        else:
            tarefa_encontrada['concluida'] = True
            save_tasks(tasks)
            await ctx.send(f"✅ Tarefa **#{id_tarefa}** (`{tarefa_encontrada['descricao']}`) marcada como concluída!")
    else:
        await ctx.send(f"Não consegui encontrar a tarefa com ID #{id_tarefa}.")


# --- NOVO: Comando de Lembrete (Feature 2) ---

@bot.command()
async def lembrete(ctx, tempo: str, *, mensagem: str):
    """Define um lembrete para o futuro."""
    segundos = parse_time_to_seconds(tempo)
    
    if segundos is None or segundos <= 0:
        await ctx.send("Formato de tempo inválido. Use `10m`, `2h`, `1d30m`.")
        return
        
    await ctx.send(f"Ok, {ctx.author.mention}! Vou te lembrar sobre \"{mensagem}\" em `{tempo}`.")
    
    # Espera (sem bloquear o bot)
    await asyncio.sleep(segundos)
    
    # Envia a mensagem de lembrete
    try:
        await ctx.send(f"⏰ **Lembrete!** {ctx.author.mention}: {mensagem}")
    except Exception as e:
        print(f"Não foi possível enviar o lembrete: {e}")
        
        
# --- NOVO: Comando de Wikipédia (Feature 7) ---

@bot.command()
async def wiki(ctx, *, termo: str):
    """Busca um resumo na Wikipédia."""
    
    # Mensagem de "carregando"
    msg_aguarde = await ctx.send(f"🔎 Pesquisando na Wikipédia por: `{termo}`...")
    
    try:
        # A biblioteca 'wikipedia' é síncrona (bloqueia o bot).
        # Usamos 'asyncio.to_thread' para rodá-la em uma thread 
        # separada e não travar o bot enquanto ela pesquisa.
        
        # 'auto_suggest=True' ajuda a corrigir pequenos erros de digitação
        resumo = await asyncio.to_thread(wikipedia.summary, termo, sentences=3, auto_suggest=True)
        pagina = await asyncio.to_thread(wikipedia.page, termo, auto_suggest=True)
        
        embed = discord.Embed(
            title=pagina.title,
            url=pagina.url,
            description=resumo,
            color=discord.Color.light_grey()
        )
        embed.set_footer(text=f"Fonte: Wikipédia | {pagina.url}")
        
        # Edita a mensagem de "carregando" com o resultado
        await msg_aguarde.edit(content=None, embed=embed)

    except wikipedia.exceptions.DisambiguationError as e:
        # Quando o termo é ambíguo (ex: "Java")
        opcoes = "\n".join(e.options[:5]) # Pega as 5 primeiras opções
        await msg_aguarde.edit(content=f"Muitos resultados! Seja mais específico. Opções:\n```{opcoes}```")
    except wikipedia.exceptions.PageError:
        # Quando não encontra nada
        await msg_aguarde.edit(content=f"Não consegui encontrar nada para `{termo}`.")
    except Exception as e:
        # Outro erro
        await msg_aguarde.edit(content=f"Ocorreu um erro inesperado: {e}")


# --- Rodar o Bot ---

if __name__ == "__main__":
    if TOKEN:
        bot.run(TOKEN)
    else:
        print("Erro: Token do Discord não encontrado!")
        print("Verifique se você criou o arquivo .env e definiu a variável DISCORD_TOKEN.")