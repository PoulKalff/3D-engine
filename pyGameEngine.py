#!/usr/bin/python3
import os
import sys
import math
import pygame
from pygame.time import Clock


# --- Variables ---------------------------------

pygame.init()
Version = 0.21       # inverted y axis
clock = Clock()

# --- Classes -----------------------------------

class Wireframe:
    """ Class to contain wireframes handled by viewer-class """
    def __init__(self, name):
        self.name = name
        self.vertices = []
        self.edges = []
        self.faces = []


    def extractEdges(self):
        edges = set()
        for face in self.faces:
            num_verts = len(face)
            for i in range(num_verts):
                v1 = face[i]
                v2 = face[(i + 1) % num_verts]      # Wraps the last vertex back to index 0
                edges.add(tuple(sorted((v1, v2))))  # Sort the pair so (4, 3) and (3, 4) are treated as the same edge
        self.edges = list(edges)
 

    def translate(self, axis, d):
        """ Add constant 'd' to the coordinate 'axis' of each node of a wireframe """
        for v in self.vertices:
            if axis == 'X':
                v[0] += d
            elif axis == 'Y':
                v[1] += d
            elif axis == 'Z':
                v[2] += d


    def scale(self, center, scale):
        """ Scale the wireframe from the centre of the screen """
        (centre_x, centre_y) = center
        for v in self.vertices:
            v[0] = centre_x + scale * (v[0] - centre_x)
            v[1] = centre_y + scale * (v[1] - centre_y)
            v[2] *= scale


    def findCentre(self):
        """ Find the centre of the wireframe. """
        num_nodes = len(self.vertices)
        meanX = sum(v[0] for v in self.vertices) / num_nodes
        meanY = sum(v[1] for v in self.vertices) / num_nodes
        meanZ = sum(v[2] for v in self.vertices) / num_nodes
        return (meanX, meanY, meanZ)


    def rotateZ(self, center, radians):
        (cx,cy,cz) = center
        for v in self.vertices:
            x      = v[0] - cx
            y      = v[1] - cy
            d      = math.hypot(y, x)
            theta  = math.atan2(y, x) + radians
            v[0] = cx + d * math.cos(theta)
            v[1] = cy + d * math.sin(theta)


    def rotateX(self, center, radians):
        (cx,cy,cz) = center
        for v in self.vertices:
            y      = v[1] - cy
            z      = v[2] - cz
            d      = math.hypot(y, z)
            theta  = math.atan2(y, z) + radians
            v[2] = cz + d * math.cos(theta)
            v[1] = cy + d * math.sin(theta)


    def rotateY(self, center, radians):
        (cx,cy,cz) = center
        for v in self.vertices:
            x      = v[0] - cx
            z      = v[2] - cz
            d      = math.hypot(x, z)
            theta  = math.atan2(x, z) + radians
            v[2] = cz + d * math.cos(theta)
            v[0] = cx + d * math.sin(theta)



class Engine:
    """ Displays 3D objects on a Pygame screen """

    def __init__(self, path, size):
        print('Program initiating...')
        self.path = path
        self.width = size[0]
        self.height = size[1]
        self.centre = (self.width / 2, self.height / 2, 200)  # Center of 3D space
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption('PyGame 3D Engine')
        self.background = (10,10,50)
        self.wireframes = []
        self.vList  = []        # vertices
        self.vtList = []               # absolute lister, på tværst af alle objekter
        self.vnList = []               #   gaar noget imod arkitekturen, som opdeler alt andet i wireframes....? TODO, I guess....
        self.verticeColor = (0,255,255)
        self.edgeColor = (255,255,255)
        self.faceColor = (0,0,255)
        self.nodeRadius = 2
        self.scaleFactor = 0.025
        self.moveSpeed = 4.0
        self.rotateSpeed = 0.04
        self.timer = 0
        self.counter = 0
        self.running = False
        self._keysHeld = []
        self.displayVertices = True
        self.displayEdges = True
        self.displayFaces = True
        self.readFile(self.path)


    def readFile(self, filePath):
        """Load an OBJ file into one or more Wireframes."""
        if not os.path.exists(filePath):
            sys.exit(f'File path does not exist: {filePath}')
        vertices, faces = [], []
        current_name = 'object'
        prevVertices = 0             # All vertices in prev. objects must be subjected to deal with absolute nmbering in .OBJ files
        totalVertices = 0              # All vertices in prev. objects must be subjected to deal with absolute nmbering in .OBJ files
        with open(filePath) as fh:
            for line in fh:
                if not line or line[0] == '#' or len(line) == 1 :
                    continue
                parts = line.split()
                tag = parts[0]
                if tag == 'v':
                    self.wireframes[-1].vertices.append([float(parts[1]), float(parts[2]), float(parts[3])])
                    prevVertices += 1





                elif tag == 'vt':
                    self.vtList.append(parts[1:])
                elif tag == 'vn':
                    self.vnList.append(parts[1:])



                elif tag == 'f':
                    face = [tuple(int(x) - 1 if x else None for x in (p.split('/') + ['', ''])[:3]) for p in parts[1:]]
                    self.wireframes[-1].faces.append([f[0] - totalVertices for f in face])
                elif tag == 'o':
                    self.wireframes.append(Wireframe(parts[1]))
                    totalVertices += prevVertices
                    prevVertices = 0
        for wf in self.wireframes:
            wf.extractEdges()
            print("Added object:", wf.name)
            print("   ", len(wf.vertices), "Vertices")
            print("   ", len(wf.edges), "Edges")
            print("   ", len(wf.faces), "Faces")


    def getKeys(self):
        """ Registers which keys are held down and which are released, then moves view accordingly """
        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:                    # Escape
                    self.running = False
                elif event.key == pygame.K_1: 
                    self.displayVertices = not self.displayVertices
                elif event.key == pygame.K_2:
                    self.displayEdges = not self.displayEdges
                elif event.key == pygame.K_3:
                    self.displayFaces = not self.displayFaces
                else:
                    self._keysHeld.append(event.key)
            elif event.type == pygame.KEYUP:
                if event.key in self._keysHeld:
                    self._keysHeld.remove(event.key)

        # Process keys being held down...
        if pygame.K_z in self._keysHeld:     self._scaleObjects(-self.scaleFactor)        # Z
        if pygame.K_x in self._keysHeld:     self._scaleObjects(+self.scaleFactor)        # X
        if pygame.K_UP in self._keysHeld:    self._moveObjects('Y', -self.moveSpeed)         # Up
        if pygame.K_DOWN in self._keysHeld:  self._moveObjects('Y',  self.moveSpeed)         # Down
        if pygame.K_RIGHT in self._keysHeld: self._moveObjects('X',  self.moveSpeed)         # Right
        if pygame.K_LEFT in self._keysHeld:  self._moveObjects('X', -self.moveSpeed)         # Left
        if pygame.K_s in self._keysHeld:     self._rotateObjects('X', -self.rotateSpeed)     # S
        if pygame.K_w in self._keysHeld:     self._rotateObjects('X',  self.rotateSpeed)     # W
        if pygame.K_a in self._keysHeld:     self._rotateObjects('Y',  self.rotateSpeed)     # A
        if pygame.K_d in self._keysHeld:     self._rotateObjects('Y', -self.rotateSpeed)     # D
        if pygame.K_e in self._keysHeld:     self._rotateObjects('Z',  self.rotateSpeed)     # E
        if pygame.K_q in self._keysHeld:     self._rotateObjects('Z', -self.rotateSpeed)     # Q
        

    def display(self):
        """ Draw the wireframes on the screen. """
        self.screen.fill(self.background)
        for wireframe in self.wireframes:
            if self.displayEdges:
                for edge in wireframe.edges:
                    v1, v2 = edge
                    x1, y1 = wireframe.vertices[v1][:2]
                    x2, y2 = wireframe.vertices[v2][:2]
                    pygame.draw.aaline( self.screen, 
                                        self.edgeColor, 
                                        [x1, self.height - y1],
                                        [x2, self.height - y2],
                                        1)  # subtract 1, beacuse OBJ is not 0-based!
            if self.displayVertices:
                for vertice in wireframe.vertices:
                    pygame.draw.circle( self.screen, 
                                        self.verticeColor, 
                                        (   int(vertice[0]), 
                                            int(self.height - vertice[1])), 
                                            self.nodeRadius, 
                                            0)
            if self.displayFaces:
                for face in wireframe.faces:
                    verticeList = []
                    for v in face:
                        x1, y1 = wireframe.vertices[v][:2] # subtract 1, beacuse OBJ is not 0-based!
                        verticeList.append([x1, self.height - y1])
                    pygame.draw.polygon(    self.screen, 
                                            self.faceColor, 
                                            verticeList, 
                                            0)
        pygame.display.flip()


    def _findCommonCentre(self):
        """ Go through each wireframe, add up coordinates for centres, and divide up """
        centres = [wf.findCentre() for wf in self.wireframes]
        return tuple(sum(c[i] for c in centres) / len(centres) for i in range(3))


    def _moveObjects(self, axis, d):
        """ Move all wireframes along a given axis by d units. """
        for wireframe in self.wireframes:                                   # Move all wireframes, one by one
            wireframe.translate(axis, d)
#            self.counter += d
 #           print(self.counter)


    def _scaleObjects(self, scale, centerX = None, centerY = None):
        """ Scale all wireframes by a given scale, centred on the centre of the screen. """
        centre_x = int(self.width  / 2) if centerX is None else centerX 
        centre_y = int(self.height / 2) if centerY is None else centerY
        for wireframe in self.wireframes:                                   # Scale all wireframes, one by one
            wireframe.scale((centre_x, centre_y), 1 + scale)


    def _rotateObjects(self, axis, theta):
        for wireframe in self.wireframes:                                   # Rotate all wireframes, one by one
            getattr(wireframe, 'rotate' + axis)(self.centre, theta)


    def animate(self, tick = 100):
        # Turn the Dungeon to starting position
        if self.timer >= tick and self.counter < 20 :
            self.timer -= tick
            # Tick every 1/10 second
            self._rotateObjects("Y", -0.04)
            self._rotateObjects("X", -0.04)
            self._rotateObjects("Z", 0.04)
            self._scaleObjects(0.06, 450, 500)
            self._moveObjects('Y', -11)
            self._moveObjects('X', -16)
            self.counter += 1
#            print(self.counter)



    def run(self):
        """ Start the main loop from outside """
        print('Program running... press <ESC> to quit')
   #     self.commonCentre = self._findCommonCentre()

        # place dungeon in view
        self._scaleObjects(-0.6)
        self._rotateObjects("X", 4.7)
        self._moveObjects('X', -140)
        self._moveObjects('Y', 230)



        self.running = True
        self._loop()


    def _loop(self):
        """ Main loop """
        while self.running:
            self.timer += clock.tick(60)
            self.animate()
            self.getKeys()
            self.display()
        print('\nDisplay closed...\n')
        pygame.quit()


# --- Main --------------------------------------

if __name__ == '__main__':
    objEngine = Engine('EOB_level1/eye_of_the_beholder_level1.obj', (1600, 1000))
    objEngine.displayFaces = False
    objEngine.displayVertices = False
    objEngine.run()


# --- Todo --------------------------------------
# - 1. Perspektivprojektion (Få ting længere væk til at krympe)
# - 2. Sortering af flader (Painter's Algorithm)
# - 3. Skjul bagsider (Backface Culling)
# - 4. Tilføj simpel lyssætning (Flat Shading)

