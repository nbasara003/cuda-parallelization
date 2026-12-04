# Store Management with Blockchain

An online store backend built from Flask microservices, with order payments settled through an Ethereum smart contract. Every service runs in Docker and is wired together with Docker Compose.

## Architecture

| Service | Port | Role |
|---|---|---|
| `auth` | 5001 | Registers customers and couriers, logs users in, and issues JWTs with role claims (`owner`, `customer`, `courier`) |
| `vlasnik` (owner) | 5002 | Bulk product import from CSV, plus product and category sales statistics |
| `customer` | 5003 | Product search, placing orders, order status, payment invoices, confirming delivery |
| `courier` | 5004 | Lists orders waiting for delivery and picks them up |
| `usersdb`, `prodavnicadb` | — | Two MySQL databases (users, store) |
| `ganache` | 8545 | Local Ethereum test chain |
| `keygen` | — | One-off job that funds the store owner's account on Ganache |
| `adminer` | 8088 | Web UI for the databases |

The services are split across separate Docker networks, so the auth service never shares a network with the store database.

## Blockchain flow

Each order deploys its own `OrderContract` (`prodavnica/OrderContract.sol`, Solidity 0.8):

1. **Order**: the customer places an order with an Ethereum address, and the owner deploys a contract for the order total.
2. **Invoice**: `/generate_invoice` returns an unsigned `pay()` transaction for the customer to sign and send.
3. **Pickup**: a courier can only pick up a paid order. The owner then records the courier's address on the contract.
4. **Delivery**: when the customer confirms delivery, the contract pays out its balance: 80% to the owner and 20% to the courier.

The contracts are compiled at runtime with `py-solc-x` and called through `web3.py`.

## Tech stack

Python, Flask, Flask-JWT-Extended, SQLAlchemy, MySQL, Solidity, web3.py, Ganache, Docker Compose

## Running

```bash
docker compose -f projekat.yaml up --build
```

The auth service creates the roles and a default owner account on first start (see `adminInit.py`).

> All credentials, JWT secrets and private keys in this repo are local development values. The keys belong to Ganache's deterministic test accounts and hold nothing of value.

## Layout

```
├── main.py, models.py, ...   # auth service
├── auth.dockerfile
├── projekat.yaml             # full Docker Compose setup
└── prodavnica/               # store services (owner, customer, courier) and smart contract
```
