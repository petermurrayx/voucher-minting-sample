// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC721/ERC721.sol";
import "@openzeppelin/contracts/token/ERC721/extensions/ERC721URIStorage.sol";
import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/utils/cryptography/ECDSA.sol";
import "@openzeppelin/contracts/utils/cryptography/EIP712.sol";

contract LazyNFT is ERC721URIStorage, EIP712, Ownable {
    using ECDSA for bytes32;

    string private constant SIGNING_DOMAIN = "LazyNFT-Voucher";
    string private constant SIGNATURE_VERSION = "1";

    mapping(address => uint256) public pendingWithdrawals;
    mapping(uint256 => bool) public tokenMinted;

    struct NFTVoucher {
        uint256 tokenId;
        uint256 minPrice;
        string uri;
        bytes signature;
    }

    constructor(address initialOwner)
        ERC721("LazyNFT", "LNFT")
        EIP712(SIGNING_DOMAIN, SIGNATURE_VERSION)
        Ownable(initialOwner)
    {}

    /// @notice Redeems an NFTVoucher for an actual NFT, creating it in the process.
    function redeem(address redeemer, NFTVoucher calldata voucher) public payable returns (uint256) {
        // Make sure signature is valid and get the address of the signer
        address signer = _verify(voucher);

        // Make sure that the signer is authorized to mint NFTs
        require(signer == owner(), "Signature invalid or unauthorized");

        // Make sure that the redeemer is paying enough to cover the buyer's cost
        require(msg.value >= voucher.minPrice, "Insufficient funds to redeem");

        // Make sure token hasn't been minted already
        require(!tokenMinted[voucher.tokenId], "Token already minted");

        // First assign the token to the signer, to establish provenance on-chain
        _mint(signer, voucher.tokenId);
        _setTokenURI(voucher.tokenId, voucher.uri);

        // Transfer the token to the redeemer
        _transfer(signer, redeemer, voucher.tokenId);

        // Mark token as minted
        tokenMinted[voucher.tokenId] = true;

        // Record payment to signer's withdrawal balance
        pendingWithdrawals[signer] += msg.value;

        return voucher.tokenId;
    }

    /// @notice Transfers all pending withdrawal balance to the caller
    function withdraw() public {
        require(owner() == msg.sender, "Only owner can withdraw");
        
        address payable receiver = payable(msg.sender);

        uint amount = pendingWithdrawals[receiver];
        require(amount > 0, "No funds to withdraw");
        
        // zero account before transfer to prevent re-entrancy attack
        pendingWithdrawals[receiver] = 0;
        receiver.transfer(amount);
    }

    /// @notice Returns a hash of the given NFTVoucher, prepared using EIP712 typed data hashing rules.
    function _hash(NFTVoucher calldata voucher) internal view returns (bytes32) {
        return _hashTypedDataV4(keccak256(abi.encode(
            keccak256("NFTVoucher(uint256 tokenId,uint256 minPrice,string uri)"),
            voucher.tokenId,
            voucher.minPrice,
            keccak256(bytes(voucher.uri))
        )));
    }

    /// @notice Verifies the signature for a given NFTVoucher, returning the address of the signer.
    function _verify(NFTVoucher calldata voucher) internal view returns (address) {
        bytes32 digest = _hash(voucher);
        return ECDSA.recover(digest, voucher.signature);
    }

    /// @notice Returns the chain id of the current blockchain.
    function getChainID() external view returns (uint256) {
        uint256 id;
        assembly {
            id := chainid()
        }
        return id;
    }
}
