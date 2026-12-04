// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract OrderContract {
    address payable public owner;
    address payable public customer;
    address payable public courier;
    uint256 public kolicina;
    bool public isPaid;
    bool public isDelivered;

    constructor(address payable kupac, uint256 kol, address payable vlasnik) {
        customer = kupac;
        kolicina = kol;
        owner = vlasnik;
        isPaid = false;
        isDelivered = false;
    }

    function pay() external payable {
        require(msg.sender == customer, "not the right customer");
        require(!isPaid, "already paid");
        require(msg.value == kolicina, "incorrect amount");
        isPaid = true;
    }

    function set_courier(address payable _courier) external {
        require(msg.sender == owner, "only the owner can execute this");
        require(isPaid, "already paid");
        require(!isDelivered, "already delivered!");
        courier = _courier;
    }

    function transfer_money() external {
        require(msg.sender == owner, "only the owner can transfer funds to courier and customer");
        require(isPaid, "contract not paid");
        require(courier != address(0), "courier null; pickup is not executed");
        require(!isDelivered, "already delivered; pickup is exectured; money already trasnfered");
        isDelivered = true;
        uint256 total = address(this).balance;
        uint256 courierShare = total * 20 / 100;
        uint256 ownerShare = total - courierShare;
        courier.transfer(courierShare);
        owner.transfer(ownerShare);
    }
}
