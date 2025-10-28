import textwrap
from datetime import datetime

# ====================================================================
# FUNÇÕES DE UTILIDADE E ENTRADA
# ====================================================================

def obter_valor_numerico(prompt, tipo=float):
    """Solicita e valida a entrada de números (float ou int)."""
    while True:
        entrada = input(prompt)
        entrada_tratada = entrada.replace(",", ".").strip()
        try:
            # Garante que a entrada de CPF/str não seja convertida
            if tipo == str:
                if not entrada_tratada:
                    raise ValueError("O campo não pode ser vazio.")
                return entrada_tratada
            return tipo(entrada_tratada)
        except ValueError as e:
            print(f"@@@ Operação falhou! Entrada inválida. {e} @@@")

def menu():
    menu_texto = """\n
    ============ MENU (POO) ============
    [d]\tDepositar
    [s]\tSacar
    [e]\tExtrato
    [nu]\tNovo cliente (Pessoa Física)
    [nc]\tNova conta (Corrente)
    [lc]\tListar contas
    [q]\tSair
    => """
    return input(textwrap.dedent(menu_texto))


def log_transacao(func):
    """Decorator para registrar a data/hora das transações."""
    def wrapper(*args, **kwargs):
        resultado = func(*args, **kwargs)
        # Assumindo que a instância da Conta é o primeiro argumento (self)
        conta = args[0]
        agora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        
        if resultado is True: # Sucesso na transação
             print(f"[{agora}] Transação ({func.__name__}) realizada com sucesso.")
        else: # Falha na transação
             print(f"[{agora}] Falha na transação ({func.__name__}).")
        return resultado
    return wrapper

# ====================================================================
# CLASSES DE DOMÍNIO
# ====================================================================

class Cliente:
    def __init__(self, endereco):
        self.endereco = endereco
        self.contas = []

    def realizar_transacao(self, conta, transacao):
        # Transacao deve ser um objeto Sacar ou Depositar
        transacao.registrar(conta)

    def adicionar_conta(self, conta):
        self.contas.append(conta)

class PessoaFisica(Cliente):
    def __init__(self, cpf, nome, data_nascimento, endereco):
        super().__init__(endereco)
        self.cpf = cpf
        self.nome = nome
        self.data_nascimento = data_nascimento

class Historico:
    def __init__(self):
        self._transacoes = []

    @property
    def transacoes(self):
        return self._transacoes

    def adicionar_transacao(self, transacao):
        self._transacoes.append(
            {
                "tipo": transacao.__class__.__name__,
                "valor": transacao.valor,
                "data": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
            }
        )

class Conta:
    def __init__(self, numero, cliente):
        self._saldo = 0
        self._numero = numero
        self._agencia = "0001"
        self._cliente = cliente
        self._historico = Historico()

    @classmethod
    def nova_conta(cls, cliente, numero):
        return cls(numero, cliente)

    @property
    def saldo(self):
        return self._saldo

    @property
    def numero(self):
        return self._numero

    @property
    def agencia(self):
        return self._agencia

    @property
    def cliente(self):
        return self._cliente

    @property
    def historico(self):
        return self._historico
    
    @log_transacao
    def sacar(self, valor):
        # A lógica de saque será implementada na subclasse ContaCorrente
        raise NotImplementedError("Método deve ser implementado na subclasse")

    @log_transacao
    def depositar(self, valor):
        if valor > 0:
            self._saldo += valor
            self._historico.adicionar_transacao(Deposito(valor))
            return True
        else:
            print("\n@@@ Operação falhou! O valor deve ser positivo. @@@")
            return False

class ContaCorrente(Conta):
    def __init__(self, numero, cliente, limite=500, limite_saques=3):
        super().__init__(numero, cliente)
        self.limite = limite
        self.limite_saques = limite_saques

    @log_transacao
    def sacar(self, valor):
        numero_saques = len(
            [transacao for transacao in self.historico.transacoes 
             if transacao["tipo"] == Saque.__name__]
        )

        excedeu_saldo = valor > self.saldo
        excedeu_limite = valor > self.limite
        excedeu_saques = numero_saques >= self.limite_saques

        if excedeu_saldo:
            print("\n@@@ Operação falhou! Você não tem saldo suficiente. @@@")
        elif excedeu_limite:
            print(f"\n@@@ Operação falhou! O valor do saque excede o limite (R$ {self.limite:.2f}). @@@")
        elif excedeu_saques:
            print(f"\n@@@ Operação falhou! Número máximo de saques ({self.limite_saques}) excedido. @@@")
        elif valor > 0:
            self._saldo -= valor
            self.historico.adicionar_transacao(Saque(valor))
            return True # Sucesso
        else:
            print("\n@@@ Operação falhou! O valor informado é inválido. @@@")
        
        return False # Falha


# ====================================================================
# CLASSES DE TRANSAÇÃO (Estratégia de Composição)
# ====================================================================

class Transacao:
    def __init__(self, valor):
        self._valor = valor

    @property
    def valor(self):
        return self._valor

    def registrar(self, conta):
        raise NotImplementedError("Método registrar deve ser implementado")

class Saque(Transacao):
    def registrar(self, conta):
        sucesso = conta.sacar(self.valor)
        if sucesso:
            return True
        return False

class Deposito(Transacao):
    def registrar(self, conta):
        sucesso = conta.depositar(self.valor)
        if sucesso:
            return True
        return False

# ====================================================================
# FUNÇÕES DE EXECUÇÃO
# ====================================================================

def buscar_cliente(cpf, clientes):
    clientes_filtrados = [cliente for cliente in clientes if cliente.cpf == cpf]
    return clientes_filtrados[0] if clientes_filtrados else None

def criar_novo_cliente(clientes):
    cpf = obter_valor_numerico("Informe o CPF (somente número): ", tipo=str)
    
    if buscar_cliente(cpf, clientes):
        print("\n@@@ Já existe cliente com esse CPF! @@@")
        return

    nome = obter_valor_numerico("Informe o nome completo: ", tipo=str)
    data_nascimento = obter_valor_numerico("Informe a data de nascimento (dd-mm-aaaa): ", tipo=str)
    endereco = obter_valor_numerico("Informe o endereço (logradouro, nro - bairro - cidade/sigla estado): ", tipo=str)

    novo_cliente = PessoaFisica(cpf=cpf, nome=nome, data_nascimento=data_nascimento, endereco=endereco)
    clientes.append(novo_cliente)
    print("=== Cliente criado com sucesso! ===")


def criar_nova_conta(numero_conta, clientes, contas):
    cpf = obter_valor_numerico("Informe o CPF do cliente: ", tipo=str)
    cliente = buscar_cliente(cpf, clientes)

    if not cliente:
        print("\n@@@ Cliente não encontrado! Crie um novo cliente antes de abrir a conta. @@@")
        return

    # Evita que o mesmo cliente tenha duas contas com o mesmo número (embora o número seja sequencial aqui)
    # A verificação ideal seria por cliente em contas, mas para o desafio vamos simplificar.

    nova_conta = ContaCorrente.nova_conta(cliente=cliente, numero=numero_conta)
    
    cliente.adicionar_conta(nova_conta)
    contas.append(nova_conta)

    print("\n=== Conta Corrente criada com sucesso! ===")


def listar_todas_contas(contas):
    if not contas:
        print("\n@@@ Nenhuma conta cadastrada. @@@")
        return
        
    for conta in contas:
        print("=" * 40)
        print(f"Agência:\t{conta.agencia}")
        print(f"C/C:\t\t{conta.numero}")
        print(f"Titular:\t{conta.cliente.nome}")
        print(f"CPF:\t\t{conta.cliente.cpf}")
    print("=" * 40)


def exibir_historico_conta(conta):
    print("\n================ EXTRATO ================")
    transacoes = conta.historico.transacoes
    
    if not transacoes:
        print("\tNão foram realizadas movimentações.")
    else:
        for transacao in transacoes:
            tipo = transacao["tipo"].upper()
            valor = transacao["valor"]
            data = transacao["data"]
            
            # Formatação baseada no tipo de transação
            sinal = " " if tipo == "DEPOSITO" else "-"
            print(f"{data} | {tipo}: {sinal}R$ {valor:10.2f}")

    print(f"\nSaldo Atual:\tR$ {conta.saldo:10.2f}")
    print("==========================================")


# ====================================================================
# FUNÇÃO MAIN - LÓGICA DE EXECUÇÃO
# ====================================================================

def main():
    clientes = []
    contas = []
    
    while True:
        opcao = menu()

        if opcao == "d":
            cpf = obter_valor_numerico("Informe o CPF do cliente: ", tipo=str)
            cliente = buscar_cliente(cpf, clientes)
            
            if not cliente:
                print("\n@@@ Cliente não encontrado! @@@")
                continue
            
            # Simplificação: assume que o cliente tem APENAS UMA conta.
            # Em um cenário real, o cliente escolheria a conta.
            if not cliente.contas:
                print("\n@@@ Cliente não possui contas cadastradas. @@@")
                continue
            
            valor = obter_valor_numerico("Informe o valor do depósito: R$ ")
            if valor is None: continue

            deposito = Deposito(valor)
            cliente.realizar_transacao(cliente.contas[0], deposito)

        elif opcao == "s":
            cpf = obter_valor_numerico("Informe o CPF do cliente: ", tipo=str)
            cliente = buscar_cliente(cpf, clientes)
            
            if not cliente or not cliente.contas:
                print("\n@@@ Cliente ou conta não encontrado(a)! @@@")
                continue
            
            valor = obter_valor_numerico("Informe o valor do saque: R$ ")
            if valor is None: continue

            saque = Saque(valor)
            cliente.realizar_transacao(cliente.contas[0], saque)

        elif opcao == "e":
            cpf = obter_valor_numerico("Informe o CPF do cliente: ", tipo=str)
            cliente = buscar_cliente(cpf, clientes)
            
            if not cliente or not cliente.contas:
                print("\n@@@ Cliente ou conta não encontrado(a)! @@@")
                continue
            
            exibir_historico_conta(cliente.contas[0])

        elif opcao == "nu":
            criar_novo_cliente(clientes)

        elif opcao == "nc":
            numero_conta = len(contas) + 1
            criar_nova_conta(numero_conta, clientes, contas)

        elif opcao == "lc":
            listar_todas_contas(contas)

        elif opcao == "q":
            print("\nObrigado por utilizar nosso sistema bancário POO. Até logo!")
            break

        else:
            print("Operação inválida, por favor selecione novamente a opção desejada.")

if __name__ == "__main__":
    main()