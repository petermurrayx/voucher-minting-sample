"""
Voucher minting sample - voucher creation and signing module
"""
from typing import Dict, Any, List
from eth_account import Account
from eth_account.messages import encode_structured_data
from web3 import Web3
import json
from dataclasses import dataclass, asdict


@dataclass
class NFTVoucher:
    """Data class representing an NFT voucher for lazy minting"""
    token_id: int
    min_price: int  # in wei
    uri: str
    signature: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert voucher to dictionary"""
        return asdict(self)


class LazyNFTMinter:
    """
    Handles creation and signing of lazy NFT vouchers using EIP-712 standard
    """
    
    SIGNING_DOMAIN_NAME = "LazyNFT-Voucher"
    SIGNING_DOMAIN_VERSION = "1"
    
    def __init__(self, contract_address: str, chain_id: int, private_key: str):
        """
        Initialize the lazy minter
        
        Args:
            contract_address: Address of the deployed LazyNFT contract
            chain_id: Chain ID of the blockchain
            private_key: Private key of the authorized minter (with 0x prefix)
        """
        self.contract_address = Web3.to_checksum_address(contract_address)
        self.chain_id = chain_id
        self.account = Account.from_key(private_key)
        self.w3 = Web3()
        
    def create_voucher(self, token_id: int, min_price_wei: int, token_uri: str) -> NFTVoucher:
        """
        Create and sign an NFT voucher
        
        Args:
            token_id: Unique token ID
            min_price_wei: Minimum price in wei
            token_uri: Token metadata URI
            
        Returns:
            Signed NFTVoucher
        """
        # Create the structured data according to EIP-712
        structured_data = {
            "types": {
                "EIP712Domain": [
                    {"name": "name", "type": "string"},
                    {"name": "version", "type": "string"},
                    {"name": "chainId", "type": "uint256"},
                    {"name": "verifyingContract", "type": "address"}
                ],
                "NFTVoucher": [
                    {"name": "tokenId", "type": "uint256"},
                    {"name": "minPrice", "type": "uint256"},
                    {"name": "uri", "type": "string"}
                ]
            },
            "primaryType": "NFTVoucher",
            "domain": {
                "name": self.SIGNING_DOMAIN_NAME,
                "version": self.SIGNING_DOMAIN_VERSION,
                "chainId": self.chain_id,
                "verifyingContract": self.contract_address
            },
            "message": {
                "tokenId": token_id,
                "minPrice": min_price_wei,
                "uri": token_uri
            }
        }
        
        # Sign the structured data
        encoded_data = encode_structured_data(structured_data)
        signed_message = self.account.sign_message(encoded_data)
        
        # Create voucher with signature
        voucher = NFTVoucher(
            token_id=token_id,
            min_price=min_price_wei,
            uri=token_uri,
            signature=signed_message.signature.hex()
        )
        
        return voucher
    
    def create_batch_vouchers(self, 
                            start_token_id: int, 
                            count: int, 
                            min_price_wei: int,
                            uri_template: str = "ipfs://QmHash{token_id}") -> List[NFTVoucher]:
        """
        Create multiple vouchers in batch for testing at scale
        
        Args:
            start_token_id: Starting token ID
            count: Number of vouchers to create
            min_price_wei: Minimum price for each NFT
            uri_template: URI template (use {token_id} as placeholder)
            
        Returns:
            List of signed NFTVouchers
        """
        vouchers = []
        
        for i in range(count):
            token_id = start_token_id + i
            uri = uri_template.format(token_id=token_id)
            voucher = self.create_voucher(token_id, min_price_wei, uri)
            vouchers.append(voucher)
            
        return vouchers
    
    def save_vouchers_to_file(self, vouchers: List[NFTVoucher], filename: str):
        """Save vouchers to a JSON file"""
        voucher_dicts = [v.to_dict() for v in vouchers]
        
        with open(filename, 'w') as f:
            json.dump(voucher_dicts, f, indent=2)
    
    @staticmethod
    def load_vouchers_from_file(filename: str) -> List[NFTVoucher]:
        """Load vouchers from a JSON file"""
        with open(filename, 'r') as f:
            voucher_dicts = json.load(f)
            
        return [NFTVoucher(**v) for v in voucher_dicts]
    
    def verify_voucher_signature(self, voucher: NFTVoucher) -> bool:
        """
        Verify that a voucher was signed by this minter
        
        Args:
            voucher: NFTVoucher to verify
            
        Returns:
            True if signature is valid
        """
        structured_data = {
            "types": {
                "EIP712Domain": [
                    {"name": "name", "type": "string"},
                    {"name": "version", "type": "string"},
                    {"name": "chainId", "type": "uint256"},
                    {"name": "verifyingContract", "type": "address"}
                ],
                "NFTVoucher": [
                    {"name": "tokenId", "type": "uint256"},
                    {"name": "minPrice", "type": "uint256"},
                    {"name": "uri", "type": "string"}
                ]
            },
            "primaryType": "NFTVoucher",
            "domain": {
                "name": self.SIGNING_DOMAIN_NAME,
                "version": self.SIGNING_DOMAIN_VERSION,
                "chainId": self.chain_id,
                "verifyingContract": self.contract_address
            },
            "message": {
                "tokenId": voucher.token_id,
                "minPrice": voucher.min_price,
                "uri": voucher.uri
            }
        }
        
        encoded_data = encode_structured_data(structured_data)
        recovered_address = Account.recover_message(
            encoded_data,
            signature=bytes.fromhex(voucher.signature.replace('0x', ''))
        )
        
        return recovered_address.lower() == self.account.address.lower()
