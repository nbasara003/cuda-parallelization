from web3 import Web3
from solcx import compile_source, install_solc
import os

install_solc('0.8.0')
#9fe24d5c3cdc37eba433b6a30b9a2acdd4fbe418104e49ca1d43cf1b50a74a57
OWNER_PRIVATE_KEY = os.getenv("OWNER_PRIVATE_KEY")
BLOCKCHAIN_URL = os.getenv("BLOCKCHAIN_URL", "http://ganache:8545")

with open('OrderContract.sol', 'r') as f:
    CONTRACT_SOURCE = f.read()

def context():
    return Web3(Web3.HTTPProvider(BLOCKCHAIN_URL)) 

def get_abi_and_bytecode():
    compiled = compile_source(CONTRACT_SOURCE, solc_version='0.8.0')
    contract_interface = compiled['<stdin>:OrderContract']
    return contract_interface['abi'], contract_interface['bin']

def check_adr(address):
    try:
        w3 = context()
        return w3.is_address(address)
    except Exception:
        return False

def deploy(customer_address, kolicina):
    w3 = context()
    abi, bytecode = get_abi_and_bytecode()

    owner_account = w3.eth.account.from_key(OWNER_PRIVATE_KEY)
    owner_address = owner_account.address
    contract = w3.eth.contract(abi=abi, bytecode=bytecode)

    nonce = w3.eth.get_transaction_count(owner_address)
    tx = contract.constructor(
        w3.to_checksum_address(customer_address),
        kolicina,
        w3.to_checksum_address(owner_address)
    ).build_transaction({
        'from': owner_address,
        'nonce': nonce,
        'gas': 3111222,
        'gasPrice': w3.eth.gas_price
    })

    signed = w3.eth.account.sign_transaction(tx, OWNER_PRIVATE_KEY)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    return receipt.contractAddress

def generate_invoice_transaction(contract_address, customer_address, kolicina):
    w3 = context()
    abi, bytecode = get_abi_and_bytecode()
    contract = w3.eth.contract(
        address=w3.to_checksum_address(contract_address),
        abi=abi
    )
    nonce = w3.eth.get_transaction_count(w3.to_checksum_address(customer_address))
    tx = contract.functions.pay().build_transaction({
        'from': w3.to_checksum_address(customer_address),
        'value': kolicina,
        'nonce': nonce,
        'gas': 101010,
        'gasPrice': w3.eth.gas_price
    })
    return tx

def set_courier_on_contract(contract_address, courier_address):
    w3 = context()
    abi, bytecode = get_abi_and_bytecode()
    contract = w3.eth.contract(
        address=w3.to_checksum_address(contract_address),
        abi=abi
    )
    owner_account = w3.eth.account.from_key(OWNER_PRIVATE_KEY)
    owner_address = owner_account.address

    nonce = w3.eth.get_transaction_count(owner_address)
    tx = contract.functions.set_courier(
        w3.to_checksum_address(courier_address)
    ).build_transaction({
        'from': owner_address,
        'nonce': nonce,
        'gas': 101100,
        'gasPrice': w3.eth.gas_price
    })
    signed = w3.eth.account.sign_transaction(tx, OWNER_PRIVATE_KEY)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    w3.eth.wait_for_transaction_receipt(tx_hash)

def transfer_currency(contract_address):
    w3 = context()
    abi, bytecode = get_abi_and_bytecode()
    contract = w3.eth.contract(
        address=w3.to_checksum_address(contract_address),
        abi=abi
    )
    owner_account = w3.eth.account.from_key(OWNER_PRIVATE_KEY)
    owner_address = owner_account.address

    nonce = w3.eth.get_transaction_count(owner_address)
    tx = contract.functions.transfer_money().build_transaction({
        'from': owner_address,
        'nonce': nonce,
        'gas': 110111,
        'gasPrice': w3.eth.gas_price
    })
    signed = w3.eth.account.sign_transaction(tx, OWNER_PRIVATE_KEY)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    w3.eth.wait_for_transaction_receipt(tx_hash)

def is_paid(contract_address):
    w3 = context()
    abi, bytecode = get_abi_and_bytecode()
    contract = w3.eth.contract(
        address=w3.to_checksum_address(contract_address),
        abi=abi
    )
    return contract.functions.isPaid().call()
