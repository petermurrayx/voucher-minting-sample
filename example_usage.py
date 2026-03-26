"""
Example Usage: Voucher Minting Sample

This script demonstrates the local-development flow using environment variables
instead of embedded keys or contract addresses.
"""
import os

from eth_account import Account
from web3 import Web3

from lazy_nft_contract import LazyNFTContract
from lazy_nft_minter import LazyNFTMinter


def load_demo_config():
    return {
        "contract_address": os.getenv(
            "LAZY_NFT_CONTRACT_ADDRESS",
            "0x0000000000000000000000000000000000000000",
        ),
        "chain_id": int(os.getenv("LAZY_NFT_CHAIN_ID", "31337")),
        "rpc_url": os.getenv("LAZY_NFT_RPC_URL", "http://127.0.0.1:8545"),
        "minter_private_key": os.getenv("LAZY_NFT_MINTER_PRIVATE_KEY", ""),
        "redeemer_private_key": os.getenv("LAZY_NFT_REDEEMER_PRIVATE_KEY", ""),
    }


def require_config(config, *keys):
    missing = [key for key in keys if not config.get(key)]
    if missing:
        print(f"Missing required env vars for this example: {', '.join(missing)}")
        return False
    return True


def example_basic_usage(config):
    """Basic example: create and verify a single voucher."""
    if not require_config(config, "minter_private_key"):
        return

    print("\n" + "=" * 60)
    print("EXAMPLE 1: Basic Voucher Creation")
    print("=" * 60 + "\n")

    minter = LazyNFTMinter(
        config["contract_address"],
        config["chain_id"],
        config["minter_private_key"],
    )

    token_id = 1
    min_price = Web3.to_wei(0.1, "ether")
    token_uri = "ipfs://QmExampleHash123"
    voucher = minter.create_voucher(token_id, min_price, token_uri)

    print("✓ Voucher Created!")
    print(f"  Token ID: {voucher.token_id}")
    print(f"  Min Price: {Web3.from_wei(voucher.min_price, 'ether')} ETH")
    print(f"  URI: {voucher.uri}")
    print(f"  Signature: {voucher.signature[:20]}...{voucher.signature[-20:]}")
    print(f"\n✓ Signature Valid: {minter.verify_voucher_signature(voucher)}")


def example_batch_creation(config):
    """Example: create multiple vouchers at once."""
    if not require_config(config, "minter_private_key"):
        return

    print("\n" + "=" * 60)
    print("EXAMPLE 2: Batch Voucher Creation")
    print("=" * 60 + "\n")

    minter = LazyNFTMinter(
        config["contract_address"],
        config["chain_id"],
        config["minter_private_key"],
    )
    vouchers = minter.create_batch_vouchers(
        start_token_id=1000,
        count=25,
        min_price_wei=Web3.to_wei(0.05, "ether"),
        uri_template="ipfs://QmCollection/{token_id}",
    )

    print(f"✓ Created {len(vouchers)} vouchers")
    for index, voucher in enumerate(vouchers[:3], start=1):
        print(f"  {index}. Token #{voucher.token_id} - {voucher.uri}")


def example_redeem_voucher(config):
    """Example: redeem a voucher against a local node."""
    if not require_config(config, "minter_private_key", "redeemer_private_key"):
        return

    print("\n" + "=" * 60)
    print("EXAMPLE 3: Redeem Voucher")
    print("=" * 60 + "\n")

    w3 = Web3(Web3.HTTPProvider(config["rpc_url"]))
    if not w3.is_connected():
        print("Not connected to the local blockchain. Start Hardhat or Ganache first.")
        return

    minter = LazyNFTMinter(
        config["contract_address"],
        config["chain_id"],
        config["minter_private_key"],
    )
    contract = LazyNFTContract(w3, config["contract_address"])
    redeemer_account = Account.from_key(config["redeemer_private_key"])

    voucher = minter.create_voucher(
        token_id=5001,
        min_price_wei=Web3.to_wei(0.1, "ether"),
        token_uri="ipfs://QmRedeemedToken",
    )

    print(f"✓ Created voucher for token #{voucher.token_id}")
    print(f"  Redeemer: {redeemer_account.address}")
    print(f"  Price: {Web3.from_wei(voucher.min_price, 'ether')} ETH")

    try:
        result = contract.redeem_voucher(
            voucher=voucher,
            redeemer_address=redeemer_account.address,
            redeemer_private_key=config["redeemer_private_key"],
        )
        print("\n✓ NFT Minted!")
        print(f"  Transaction Hash: {result['transaction_hash']}")
        print(f"  Block Number: {result['block_number']}")
        print(f"  Gas Used: {result['gas_used']}")
    except Exception as exc:
        print(f"\nVoucher redemption failed: {exc}")


def main():
    config = load_demo_config()
    print("\n" + "=" * 60)
    print("VOUCHER MINTING SAMPLE")
    print("=" * 60 + "\n")
    example_basic_usage(config)
    example_batch_creation(config)
    example_redeem_voucher(config)


if __name__ == "__main__":
    main()
