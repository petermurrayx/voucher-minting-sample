// Hardhat deployment script for LazyNFT contract
const hre = require("hardhat");

async function main() {
  // Get the deployer account
  const [deployer] = await hre.ethers.getSigners();
  
  console.log("Deploying contracts with the account:", deployer.address);
  console.log("Account balance:", hre.ethers.formatEther(await hre.ethers.provider.getBalance(deployer.address)), "ETH");

  // Get the contract factory
  const LazyNFT = await hre.ethers.getContractFactory("LazyNFT");
  
  // Deploy the contract (deployer is the minter/owner)
  console.log("\nDeploying LazyNFT contract...");
  const lazyNFT = await LazyNFT.deploy(deployer.address);
  
  await lazyNFT.waitForDeployment();
  
  const contractAddress = await lazyNFT.getAddress();
  
  console.log("✓ LazyNFT deployed to:", contractAddress);
  console.log("✓ Owner/Minter:", deployer.address);
  
  // Verify the chain ID
  const chainId = await lazyNFT.getChainID();
  console.log("✓ Chain ID:", chainId.toString());
  
  console.log("\n" + "=".repeat(60));
  console.log("DEPLOYMENT SUCCESSFUL");
  console.log("=".repeat(60));
  console.log("\nNext steps:");
  console.log("1. Update contract_address in Python scripts to:", contractAddress);
  console.log("2. Update chain_id to:", chainId.toString());
  console.log("3. Run: python example_usage.py");
  console.log("=".repeat(60) + "\n");
}

main()
  .then(() => process.exit(0))
  .catch((error) => {
    console.error(error);
    process.exit(1);
  });
