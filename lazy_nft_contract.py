"""
Lazy NFT Contract Interaction Module
"""
from typing import Dict, Any, Optional
from web3 import Web3
from web3.contract import Contract
from eth_account import Account
import json
from lazy_nft_minter import NFTVoucher


class LazyNFTContract:
    """
    Handles interaction with the deployed LazyNFT smart contract
    """
    
    # Simplified ABI - include only the functions we need
    CONTRACT_ABI = [
        {
            "inputs": [
                {"internalType": "address", "name": "redeemer", "type": "address"},
                {
                    "components": [
                        {"internalType": "uint256", "name": "tokenId", "type": "uint256"},
                        {"internalType": "uint256", "name": "minPrice", "type": "uint256"},
                        {"internalType": "string", "name": "uri", "type": "string"},
                        {"internalType": "bytes", "name": "signature", "type": "bytes"}
                    ],
                    "internalType": "struct LazyNFT.NFTVoucher",
                    "name": "voucher",
                    "type": "tuple"
                }
            ],
            "name": "redeem",
            "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
            "stateMutability": "payable",
            "type": "function"
        },
        {
            "inputs": [],
            "name": "withdraw",
            "outputs": [],
            "stateMutability": "nonpayable",
            "type": "function"
        },
        {
            "inputs": [{"internalType": "address", "name": "", "type": "address"}],
            "name": "pendingWithdrawals",
            "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
            "stateMutability": "view",
            "type": "function"
        },
        {
            "inputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
            "name": "tokenMinted",
            "outputs": [{"internalType": "bool", "name": "", "type": "bool"}],
            "stateMutability": "view",
            "type": "function"
        },
        {
            "inputs": [{"internalType": "uint256", "name": "tokenId", "type": "uint256"}],
            "name": "tokenURI",
            "outputs": [{"internalType": "string", "name": "", "type": "string"}],
            "stateMutability": "view",
            "type": "function"
        },
        {
            "inputs": [{"internalType": "uint256", "name": "tokenId", "type": "uint256"}],
            "name": "ownerOf",
            "outputs": [{"internalType": "address", "name": "", "type": "address"}],
            "stateMutability": "view",
            "type": "function"
        },
        {
            "inputs": [],
            "name": "getChainID",
            "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
            "stateMutability": "view",
            "type": "function"
        }
    ]
    
    def __init__(self, w3: Web3, contract_address: str):
        """
        Initialize contract interface
        
        Args:
            w3: Web3 instance connected to blockchain
            contract_address: Address of deployed LazyNFT contract
        """
        self.w3 = w3
        self.contract_address = Web3.to_checksum_address(contract_address)
        self.contract: Contract = w3.eth.contract(
            address=self.contract_address,
            abi=self.CONTRACT_ABI
        )
    
    def redeem_voucher(self, 
                      voucher: NFTVoucher, 
                      redeemer_address: str,
                      redeemer_private_key: str,
                      value_wei: Optional[int] = None) -> Dict[str, Any]:
        """
        Redeem a voucher to mint an NFT
        
        Args:
            voucher: NFTVoucher to redeem
            redeemer_address: Address of the redeemer
            redeemer_private_key: Private key of redeemer
            value_wei: Amount to pay (defaults to voucher.min_price)
            
        Returns:
            Transaction receipt
        """
        if value_wei is None:
            value_wei = voucher.min_price
            
        # Prepare voucher tuple for contract call
        voucher_tuple = (
            voucher.token_id,
            voucher.min_price,
            voucher.uri,
            bytes.fromhex(voucher.signature.replace('0x', ''))
        )
        
        # Build transaction
        redeemer_checksum = Web3.to_checksum_address(redeemer_address)
        
        transaction = self.contract.functions.redeem(
            redeemer_checksum,
            voucher_tuple
        ).build_transaction({
            'from': redeemer_checksum,
            'value': value_wei,
            'gas': 500000,
            'gasPrice': self.w3.eth.gas_price,
            'nonce': self.w3.eth.get_transaction_count(redeemer_checksum)
        })
        
        # Sign and send transaction
        signed_txn = self.w3.eth.account.sign_transaction(
            transaction,
            private_key=redeemer_private_key
        )
        
        tx_hash = self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)
        tx_receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        
        return {
            'transaction_hash': tx_hash.hex(),
            'block_number': tx_receipt['blockNumber'],
            'gas_used': tx_receipt['gasUsed'],
            'status': tx_receipt['status']
        }
    
    def is_token_minted(self, token_id: int) -> bool:
        """Check if a token has been minted"""
        return self.contract.functions.tokenMinted(token_id).call()
    
    def get_token_uri(self, token_id: int) -> str:
        """Get the URI for a minted token"""
        return self.contract.functions.tokenURI(token_id).call()
    
    def get_token_owner(self, token_id: int) -> str:
        """Get the owner of a minted token"""
        return self.contract.functions.ownerOf(token_id).call()
    
    def get_pending_withdrawal(self, address: str) -> int:
        """Get pending withdrawal balance for an address"""
        checksum_addr = Web3.to_checksum_address(address)
        return self.contract.functions.pendingWithdrawals(checksum_addr).call()
    
    def withdraw(self, owner_private_key: str) -> Dict[str, Any]:
        """
        Withdraw pending balance (only owner can call)
        
        Args:
            owner_private_key: Private key of contract owner
            
        Returns:
            Transaction receipt
        """
        account = Account.from_key(owner_private_key)
        
        transaction = self.contract.functions.withdraw().build_transaction({
            'from': account.address,
            'gas': 100000,
            'gasPrice': self.w3.eth.gas_price,
            'nonce': self.w3.eth.get_transaction_count(account.address)
        })
        
        signed_txn = self.w3.eth.account.sign_transaction(
            transaction,
            private_key=owner_private_key
        )
        
        tx_hash = self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)
        tx_receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        
        return {
            'transaction_hash': tx_hash.hex(),
            'gas_used': tx_receipt['gasUsed'],
            'status': tx_receipt['status']
        }
    
    def get_chain_id(self) -> int:
        """Get the chain ID from the contract"""
        return self.contract.functions.getChainID().call()
