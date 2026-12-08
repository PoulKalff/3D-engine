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
    AXESARRAY1 = {'X': 0, 'Y': 1, 'Z': 2}
    AXESARRAY2 = {'X': (2, 1), 'Y': (2, 0), 'Z': (0, 1)}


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
        i = self.AXESARRAY1[axis.upper()]
        for v in self.vertices:
            v[i] += d


    def scale(self, center, scale):
        """ Scale the wireframe around a 3D center point """
        (centre_x, centre_y, centre_z) = center
        for v in self.vertices:
            v[0] = centre_x + scale * (v[0] - centre_x)
            v[1] = centre_y + scale * (v[1] - centre_y)
            v[2] = centre_z + scale * (v[2] - centre_z)


    def findCentre(self):
        """ Find the centre of the wireframe. """
        num_nodes = len(self.vertices)
        meanX = sum(v[0] for v in self.vertices) / num_nodes
        meanY = sum(v[1] for v in self.vertices) / num_nodes
        meanZ = sum(v[2] for v in self.vertices) / num_nodes
        return (meanX, meanY, meanZ)


    def rotate(self, axis, radians, center):
        # Kortlægger hver akse til (cos_indeks, sin_indeks)
        i, j = self.AXESARRAY2[axis.upper()]
        cos_a = math.cos(radians)
        sin_a = math.sin(radians)
        ci, cj = center[i], center[j]

        for v in self.vertices:
            a = v[i] - ci
            b = v[j] - cj
            v[i] = ci + (a * cos_a - b * sin_a)
            v[j] = cj + (a * sin_a + b * cos_a)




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
        self.background = (10, 10, 50)
        self.wireframes = []
        self.vtList = []               # absolute lister, på tværst af alle objekter
        self.vnList = []               #   gaar noget imod arkitekturen, som opdeler alt andet i wireframes....? TODO, I guess....
        self.verticeColor = (0,255,255)
        self.edgeColor = (255,255,255)
        self.faceColor = (0,0,255)
        self.fov = 500  # Synsvidde / brændvidde (jo højere tal, jo mere "zoom")
        self.scaleFactor = 0.025
        self.moveSpeed = 4.0
        self.rotateSpeed = 0.04
        self.useProjection = True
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
                    if not self.wireframes:         # hvis OBJ-filen ikke angiver navn foer foerste wireframes
                        self.wireframes.append(Wireframe(current_name))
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
                elif event.key == pygame.K_4:
                    self.useProjection = not self.useProjection
                else:
                    self._keysHeld.append(event.key)
            elif event.type == pygame.KEYUP:
                if event.key in self._keysHeld:
                    self._keysHeld.remove(event.key)

        # Process keys being held down...
        if pygame.K_z in self._keysHeld:     self._scaleObjects(-self.scaleFactor)           # Z
        if pygame.K_x in self._keysHeld:     self._scaleObjects(+self.scaleFactor)           # X
        if pygame.K_RIGHT in self._keysHeld: self._moveObjects('X',  self.moveSpeed)         # Right
        if pygame.K_LEFT in self._keysHeld:  self._moveObjects('X', -self.moveSpeed)         # Left
        if pygame.K_UP in self._keysHeld:    self._moveObjects('Y', -self.moveSpeed)         # Up
        if pygame.K_DOWN in self._keysHeld:  self._moveObjects('Y',  self.moveSpeed)         # Down
        if pygame.K_r in self._keysHeld:     self._moveObjects('Z', -self.moveSpeed * 5)     # Ryk tættere på
        if pygame.K_f in self._keysHeld:     self._moveObjects('Z', +self.moveSpeed * 5)     # Ryk længere væk
        if pygame.K_s in self._keysHeld:     self._rotateObjects('X', -self.rotateSpeed)     # S
        if pygame.K_w in self._keysHeld:     self._rotateObjects('X',  self.rotateSpeed)     # W
        if pygame.K_a in self._keysHeld:     self._rotateObjects('Y',  self.rotateSpeed)     # A
        if pygame.K_d in self._keysHeld:     self._rotateObjects('Y', -self.rotateSpeed)     # D
        if pygame.K_e in self._keysHeld:     self._rotateObjects('Z',  self.rotateSpeed)     # E
        if pygame.K_q in self._keysHeld:     self._rotateObjects('Z', -self.rotateSpeed)     # Q

        

    def projection(self, v):
        """ Konverter et 3D-punkt [x, y, z] til 2D-skærmkoordinater med perspektiv """
        # Undgå division med 0 og punkter bag kameraet
        if v[2] <= 1:
            return None

        # Beregn afstand fra skærmens centrum
        dx = v[0] - self.width / 2
        dy = v[1] - self.height / 2

        # Perspektiv-skalering (jo større z, jo mindre faktor)
        factor = self.fov / v[2]
        screen_x = self.width / 2 + dx * factor
        screen_y = self.height - (self.height / 2 + dy * factor)
        return (screen_x, screen_y)


    def display(self):
        """ Draw the wireframes on the screen. """
        self.screen.fill(self.background)
        for wireframe in self.wireframes:
            # 1. Beregn 2D-skærmpunkter (med eller uden perspektiv)
            if self.useProjection:
                projected = [self.projection(v) for v in wireframe.vertices]
            else:
                projected = [(v[0], self.height - v[1]) for v in wireframe.vertices]

            # 2. Tegn solide flader (Painter's Algorithm: bagerst til forrest)
            if self.displayFaces:
                # Saml (gennemsnitlig Z-dybde, flade) for alle flader
                faces_with_depth = []
                for face in wireframe.faces:
                    avg_z = sum(wireframe.vertices[v][2] for v in face) / len(face)
                    faces_with_depth.append((avg_z, face))

                # Sorter så højeste Z (længst væk) kommer først
                faces_with_depth.sort(key=lambda item: item[0], reverse=True)

                for avg_z, face in faces_with_depth:
                    verticeList = [projected[v] for v in face if projected[v] is not None]
                    if len(verticeList) >= 3:
                        pygame.draw.polygon(self.screen, self.faceColor, verticeList, 0)
                        if self.displayEdges:
                            pygame.draw.polygon(self.screen, self.edgeColor, verticeList, 1)

            # 3. Hvis flader er slået fra (tast 3), tegn kun det rene trådnet
            elif self.displayEdges:
                for edge in wireframe.edges:
                    v1, v2 = edge
                    p1, p2 = projected[v1], projected[v2]
                    if p1 and p2:
                        pygame.draw.aaline(self.screen, self.edgeColor, p1, p2, 1)

            # 4. Tegn hjørnepunkter (tast 1)
            if self.displayVertices:
                for p in projected:
                    if p:
                        pygame.draw.circle(self.screen, self.verticeColor, (int(p[0]), int(p[1])), 2, 0)
        pygame.display.flip()


    def _findCommonCentre(self):
        """ Go through each wireframe, add up coordinates for centres, and divide up """
        centres = [wf.findCentre() for wf in self.wireframes]
        return tuple(sum(c[i] for c in centres) / len(centres) for i in range(3))


    def _moveObjects(self, axis, d):
        """ Move all wireframes along a given axis by d units. """
        for wireframe in self.wireframes:                                   # Move all wireframes, one by one
            wireframe.translate(axis, d)


    def _scaleObjects(self, scale, x = None, y = None, z = None):
        """ Scale all wireframes by a given scale around a 3D center point. """
        for wireframe in self.wireframes:
            if x is None:
                wfCenter = wireframe.findCentre()
            else:
                wfCenter = (x, y, z)
            wireframe.scale(wfCenter, 1 + scale)


    def _rotateObjects(self, axis, radians, x = None, y = None, z = None):
        for wireframe in self.wireframes:                                   # Rotate all wireframes, one by
            if x is None:
                wfCenter = wireframe.findCentre()
            else:
                wfCenter = (x, y, z)
            wireframe.rotate(axis, radians, wfCenter)


    def animate(self, tick = 100):
        # Turn the Dungeon to starting position
        if self.timer >= tick and self.counter < 75 :
            self.timer -= tick
            if self.counter < 30:
                self._rotateObjects("Y", -0.04)
                self._rotateObjects("X", -0.04)
                self._rotateObjects("Z", 0.04)
                self._scaleObjects(0.06, 450, 500, 200)
                self._moveObjects('Y', 5)
                self._moveObjects('X', -12)
            if self.counter > 10:
                print("going")
                self._moveObjects('Z', -100)
            self.counter += 1


    def run(self):
        """ Start the main loop from outside """
        print('Program running... press <ESC> to quit')
        # place dungeon in view
        self._scaleObjects(-0.6)
        self._rotateObjects("x", 4.7)
        self._moveObjects('X', -270)
        self._moveObjects('Y', 390)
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
    objEngine = Engine('objects/eobLevel1.obj', (1600, 1000))
    objEngine.displayFaces = False
    objEngine.displayVertices = False
    objEngine.run()


# --- Todo --------------------------------------

# - Tegn XYZ-akse (on/off)
# - Skjul bagsider (Backface Culling)
# - Tilføj simpel lyssætning (Flat Shading)

