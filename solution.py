import json

class AuctionSystem:
    def __init__(self):
        self.bidders = {}
        self.sellers = {}
        self.auctions = {}
        self.proxyBids = {}
    
    def registerBidder(self,timestamp,bidderId,name)->bool:
        if bidderId in self.bidders:
            return False
        self.bidders[bidderId] = {
            'timestamp':timestamp,
            'name':name
        }
        return True
    
    def registerSeller(self,timestamp,sellerId)->None:
        if sellerId in self.sellers:
            return None
        self.sellers[sellerId] = {
            'timestamp':timestamp,
        }
    
    def createAuction(self,timestamp,sellerId,auctionId,item,reservePrice,minIncrement,endTime)->bool:
        if sellerId not in self.sellers:
            return False
        self.auctions[auctionId] = {
            'timestamp':timestamp,
            'sellerId':sellerId,
            'item':item,
            'reservePrice':reservePrice,
            'minimumBid':None,
            'minIncrement':minIncrement,
            'startTime':timestamp,
            'endTime':endTime,
            'bids':[]
        }
        return True
    
    def placeBid(self,timestamp,bidderId,auctionId,amount)->int|None:
        if bidderId not in self.bidders or auctionId not in self.auctions:
            return None
        auction = self.auctions[auctionId]
        if auction['minimumBid'] is None and auction['reservePrice']>amount:
            return None
        if auction['endTime']<=timestamp or timestamp<auction['startTime']:
            return None
        if auction['minimumBid'] is not None and amount < auction['minimumBid']:
            return None
        auction['bids'].append({'timestamp':timestamp,'bidderId':bidderId,'amount':amount})
        auction['minimumBid'] = amount + auction['minIncrement']
        return amount
    
    def closeAuction(self,timestamp,auctionId)->str|None:
        if auctionId not in self.auctions:
            return None
        auction = self.auctions[auctionId]
        if auction['minimumBid'] is None:
            return None
        bestBid = auction['bids'][-1]
        return f"{bestBid['bidderId']}:{bestBid['amount']}"
    
    def getBidHistory(self,timestamp,aunctionId)->list[str]:
        if aunctionId not in self.auctions:
            return []
        auction = self.auctions[aunctionId]
        bids = [(val['bidderId'],val['amount'],val['timestamp']) for val in auction['bids']]
        bids = sorted(bids,key=lambda x:x[2])
        return [f"{val[0]}:{val[1]}@{val[2]}" for val in bids]
    
    def getActiveAuctions(self,timestamp)->list[str]:
        auctions = [(aId,info['endTime']) for aId,info in self.auctions.items() if info['startTime']<=timestamp<info['endTime']]
        auctions = sorted(auctions,key=lambda x:x[1])
        return [val[0] for val in auctions]
    
    def getTopBidders(self,timestamp,n)->list[str]:
        topBidders = {}
        for info in self.auctions.values():
            for bid in info['bids']:
                if bid['bidderId'] not in topBidders:
                    topBidders[bid['bidderId']] = 0
                topBidders[bid['bidderId']]+= bid['amount']
        topBidders = sorted(topBidders.items(),key=lambda x:-x[1])
        return [f"{val[0]}({val[1]})" for val in topBidders[:n]]
    
    def placeProxyBid(self,timestamp,bidderId,auctionId,maxAmount)->int|None:
        if bidderId not in self.bidders or auctionId not in self.auctions:
            return None
        self.proxyBids[(bidderId,auctionId)] = maxAmount
        auction = self.auctions[auctionId]
        proxies = sorted(
                    [(bid_id, amt) for (bid_id, a_id), amt in self.proxyBids.items() if a_id == auctionId],
                    key=lambda x: -x[1]
                )
        if len(proxies) >= 2:
            winner_id, winner_max = proxies[0]
            _, second_max = proxies[1]
            winning_price = second_max + auction['minIncrement']
        elif len(proxies) == 1:
            winner_id, winner_max = proxies[0]
            winning_price = auction['minimumBid'] if auction['minimumBid'] is not None else auction['reservePrice']
        else:
            return None

        auction['bids'].append({'timestamp': timestamp, 'bidderId': winner_id, 'amount': winning_price})
        auction['minimumBid'] = winning_price + auction['minIncrement']
        return winning_price
    
    def getProxyStatus(self,timestamp,bidderId,auctionId)->int|None:
        if (bidderId,auctionId) not in self.proxyBids:
            return None
        return self.proxyBids[(bidderId,auctionId)]
    
    def getWatchlist(self,timestamp,bidderId)->list[str]:
        activeActions = set()
        expiredActions = set()
        for aId,info in self.auctions.items():
            for bid in info['bids']:
                if bid['bidderId']==bidderId and info['startTime']<=timestamp<info['endTime']:
                    activeActions.add(aId)
                elif bid['bidderId']==bidderId and (timestamp<info['startTime'] or timestamp>info['endTime']):
                    expiredActions.add(aId)
        result = list(activeActions)+list(expiredActions)
        return result
    
    def getSellerReport(self,timestamp,sellerId,startTime,endTime)->str:
        if sellerId not in self.sellers:
            return ""
        totalAuctions = sum(1 for info in self.auctions.values() if info['sellerId']==sellerId and info['startTime']<endTime and info['endTime']>startTime)
        totalSold = sum(1 for info in self.auctions.values() if info['sellerId']==sellerId and info['minimumBid'] is not None and info['startTime']<endTime and info['endTime']>startTime)
        revenue = [info['bids'][-1]['amount'] for info in self.auctions.values() if info['sellerId']==sellerId and info['minimumBid'] is not None and info['startTime']<endTime and info['endTime']>startTime]
        totalRevenue = sum(revenue)
        fees = [0.05*val for val in revenue]
        totalFees = sum(fees)
        return json.dumps({'total_auctions':totalAuctions,'total_sold':totalSold,'total_revenue':totalRevenue,'total_fees':totalFees})
    
    def getUnsoldItems(self,timestamp,sellerId)->list[str]:
        return [aId for aId,info in self.auctions.items() if info['sellerId']==sellerId and  timestamp>info['endTime'] and info['minimumBid'] is None]
    
    def extendAuction(self,timestamp,auctionId,extensionSeconds)->bool:
        if auctionId not in self.auctions:
            return False
        auction = self.auctions[auctionId]
        if auction['endTime']<timestamp:
            return False
        if not auction['bids'] or timestamp - auction['bids'][-1]['timestamp']>300:
            return False
        auction['endTime']+=extensionSeconds
        return True





    

if __name__ == "__main__":
    ahs = AuctionSystem()
    assert(ahs.registerBidder(1,"bidder1","name1")) == True
    assert(ahs.registerSeller(1,"seller1")) == None
    assert(ahs.createAuction(1,"seller1","auction1","item1",10,2,4)) == True
    assert(ahs.placeBid(2,"bidder1","auction1",14))==14
    assert(ahs.closeAuction(1,"auction1"))=="bidder1:14"

        
        
