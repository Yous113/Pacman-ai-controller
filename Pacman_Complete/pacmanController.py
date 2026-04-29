from constants import *

"""
   The PacmanController class consists of a Finite State Machine with 4 states: FLEE, SEEK_POWER, HUNT, and EAT.

   FLEE: 
    In this state, Pac Man flees from the nearest visible ghost. 
    The direction chosen is the one that maximizes the distance from the nearest ghost.

   SEEK_POWER: 
    In this state, Pac Man seeks out the nearest power pellet with the use of A* pathfinding. 
    The direction chosen is the one that minimizes the distance to the nearest power pellet.

   HUNT: 
    In this state, Pac Man hunts down the nearest visible ghost with the use of A* pathfinding. 
    The direction chosen is the one that minimizes the distance to the nearest ghost.

   EAT: 
    In this state, Pac Man eats pellets. 
    The direction chosen is the one that maximizes the number of pellets eaten.

"""

class PacmanController:
    def __init__(self, game):
        self.game = game
        self.pacman = game.pacman
        self.state = 'EAT'

    # helper method to determine if a ghost is dangerous
    def isGhostDangerous(self, ghost):
        return ghost.visible and ghost.mode.current not in [FREIGHT, SPAWN]

    # method to compare which object is closer
    def distanceSquared(self, a, b):
        # Returns the squared distance between two points a and b

        difference = a - b
        return difference.magnitudeSquared()
    
    # heuristic function for A* 
    def heuristic(self, node, goalNode):
        # Manhattan distance heuristic for grid-based pathfinding
        return abs(node.position.x - goalNode.position.x) + abs(node.position.y - goalNode.position.y)
    
    # helper method to find the closest node to a given position
    def closestNodeToPosition(self, position):
        closestNode = None
        closestDistance = None

        for node in self.game.nodes.nodesLUT.values():
            distance = self.distanceSquared(position, node.position)

            if closestDistance is None or distance < closestDistance:
                closestDistance = distance
                closestNode = node
    
        return closestNode
    
    # helper function to find the distance to the nearest dangerous ghost
    def nearestGhost(self):
        nearestDistance = None

        for ghost in self.game.ghosts:
            if self.isGhostDangerous(ghost):
                distance = self.distanceSquared(self.pacman.position, ghost.position)

                if nearestDistance is None or distance < nearestDistance:
                    nearestDistance = distance

        return nearestDistance
    
    # helper method to find the nearest power pellet
    def nearestPowerPellet(self):
        nearestPellet = None
        nearestDistance = None

        for pellet in self.game.pellets.pelletList:
            distance = self.distanceSquared(self.pacman.position, pellet.position)

            if nearestDistance is None or distance < nearestDistance:
                nearestDistance = distance
                nearestPellet = pellet

        return nearestPellet
    
    # helper method to find the nearest freightened ghost
    def nearestFreightenedGhost(self):
        nearestGhost = None
        nearestDistance = None

        for ghost in self.game.ghosts:
            if ghost.visible and ghost.mode.current == FREIGHT:
                distance = self.distanceSquared(self.pacman.position, ghost.position)

                if nearestDistance is None or distance < nearestDistance:
                    nearestDistance = distance
                    nearestGhost = ghost

        return nearestGhost
    
    # helper method for A*
    def directionFromPath(self, path):
        """
             A* returns nodes, but Pac-Man needs a direction. 
             This method takes a list of nodes and returns the direction from the first node to the second node.
        """
        if len(path) < 2:
            return STOP
        
        nextNode = path[1]
        currentNode = path[0]

        for direction in [UP, DOWN, LEFT, RIGHT]:
            if currentNode.neighbors[direction] == nextNode:
                return direction
        
        return STOP
    
    # A* pathfinding algorithm to find the shortest path from startNode to goalNode
    def AStarSearch(self, startNode, goalNode):

        # base case checks
        if startNode is None or goalNode is None:
            return []
        
        if startNode == goalNode:
            return [startNode]
        
        openNodes = [startNode]
        cameFrom = {}
        
        costSoFar = {startNode: 0}

        # main A* loop
        while len(openNodes) > 0:
            currentNode = min(
                openNodes, 
                key=lambda node: costSoFar[node] + self.heuristic(node, goalNode)
            )

            if currentNode == goalNode:
                break

            openNodes.remove(currentNode)

            for direction in [UP, DOWN, LEFT, RIGHT]:
                nextNode = currentNode.neighbors[direction]
                
                if nextNode is None:
                    continue

                newCost = costSoFar[currentNode] + 1

                if nextNode not in costSoFar or newCost < costSoFar[nextNode]:
                    costSoFar[nextNode] = newCost
                    cameFrom[nextNode] = currentNode

                    if nextNode not in openNodes:
                        openNodes.append(nextNode)

        if goalNode not in cameFrom:
            return []
        
        path = [goalNode]
        currentNode = goalNode

        while currentNode != startNode:
            currentNode = cameFrom[currentNode]
            path.append(currentNode)

        path.reverse()
        return path            
    
    def nearestPelletDirection(self, directions):
        closestPellet = None
        closestDistance = None

        for pellet in self.game.pellets.pelletList:
            pelletNode = self.closestNodeToPosition(pellet.position)

            if pelletNode == self.pacman.node:
                continue

            distance = self.distanceSquared(self.pacman.position, pellet.position)

            if closestDistance is None or distance < closestDistance:
                closestDistance = distance
                closestPellet = pellet

        if closestPellet is None:
            return STOP

        goalNode = self.closestNodeToPosition(closestPellet.position)
        path = self.AStarSearch(self.pacman.node, goalNode)
        direction = self.directionFromPath(path)

        if direction in directions:
            return direction

        return STOP
            

    
    # Chooses the legal direction that gives Pac-Man the greatest distance from the closest visible ghost.
    def fleeDirection(self, directions):
    
        bestDirection = STOP
        safestDistance = None

        for direction in directions:
            # Estimate next position if he chooses this direction.
            nextPosition = self.pacman.node.position + self.pacman.directions[direction] * TILEWIDTH

            # Find closest ghost distance from next position.
            closestGhostDistance = None

            for ghost in self.game.ghosts:
                if self.isGhostDangerous(ghost):
                    distance = self.distanceSquared(nextPosition, ghost.position)

                    if closestGhostDistance is None or distance < closestGhostDistance:
                        closestGhostDistance = distance

            # If no visible ghosts the direction is not dangerous.
            if closestGhostDistance is None:
                closestGhostDistance = 99999  # represents safety.

            # longer distance from ghost = safer direction.
            if safestDistance is None or closestGhostDistance > safestDistance:
                safestDistance = closestGhostDistance
                bestDirection = direction

        return bestDirection
    
    def HuntGhostDirection(self, directions):
        edibleGhost = self.nearestFreightenedGhost()

        if edibleGhost is None:
            return STOP
        
        goalNode = self.closestNodeToPosition(edibleGhost.position)
        path = self.AStarSearch(self.pacman.node, goalNode)
        direction = self.directionFromPath(path)
        
        if direction in directions:
            return direction
        
        return STOP

    def SeekPowerPelletDirection(self, directions):
        closestPellet = self.nearestPowerPellet()

        if closestPellet is None:
            return STOP
        
        goalNode = self.closestNodeToPosition(closestPellet.position)
        path = self.AStarSearch(self.pacman.node, goalNode)
        direction = self.directionFromPath(path)

        if direction in directions:
            return direction
        
        return STOP
    
    def updateState(self):
        nearestGhostDistance = self.nearestGhost()
        edibleGhost = self.nearestFreightenedGhost()
        powerPellet = self.nearestPowerPellet()

        dangerDistance = (TILEWIDTH * 6) ** 2
        powerPelletSeekableDistance = (TILEWIDTH * 10) ** 2

        if nearestGhostDistance is not None and nearestGhostDistance <= dangerDistance:
            if powerPellet is not None:
                powerPelletDistance = self.distanceSquared(self.pacman.position, powerPellet.position)

                if powerPelletDistance <= powerPelletSeekableDistance:
                    self.state = "SEEK_POWER"
                else:
                    self.state = "FLEE"

        elif edibleGhost is not None:
            self.state = "HUNT"
        else:
            self.state = "EAT"

    def getNextDirection(self):
        self.updateState()

        print(self.state)

        directions = self.pacman.validDirections()
        
        if self.state == "FLEE":
            return self.fleeDirection(directions)
        
        if self.state == "SEEK_POWER":
            return self.SeekPowerPelletDirection(directions)
        
        if self.state == "HUNT":
            return self.HuntGhostDirection(directions)

        if self.state == "EAT":
            return self.nearestPelletDirection(directions)
    
        return STOP