# Voucher Minting Sample

Public-safe sample of a voucher-based lazy minting workflow using Solidity, Hardhat, and Python helpers.

Included:
- `contracts/LazyNFT.sol`
- Hardhat config plus a minimal `package.json`
- Python signing and contract interaction helpers
- env-driven example script and `.env.example`

Quick start:
```bash
npm install
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Notes:
- the example script assumes local development against a test chain
- no production deployment addresses or signing keys are embedded in this repo
