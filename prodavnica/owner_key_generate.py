from eth_account import Account
from web3 import Web3
import time
import os

w3 = Web3(Web3.HTTPProvider("http://ganache:8545"))
while True:
    try:
            w3.eth.block_number
            print("Ganache up.")
            break
    except Exception as e:
        print(f"retry: {e}")
        time.sleep(2)

OWNER_ADDRESS = os.getenv("OWNER_ADDRESS")
ACC0 = "0x4f3edf983ac636a65a842ce7c78d9aa706d3b113bce9c46f30d7d21715b23b1d"
sender = w3.eth.account.from_key(ACC0)
trans = {
    'from': sender.address,
    'to': OWNER_ADDRESS,
    'value': w3.to_wei(700, 'ether'),
    'nonce': w3.eth.get_transaction_count(sender.address),
    'gas': 42067,
    'gasPrice': w3.eth.gas_price
}
signed = w3.eth.account.sign_transaction(trans, ACC0)
w3.eth.send_raw_transaction(signed.raw_transaction)
print("kraj")