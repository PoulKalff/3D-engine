#!/usr/bin/python3

import os;          os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "1"
import sys
import math
import pygame
import warnings;
from pygame.time import Clock
from xml.dom.minidom import parse, Document


# --- Init --------------------------------------

pygame.init()
clock = Clock()


# --- Classes -----------------------------------

class Wireframe:
    """ Class to contain wireframes handled by viewer-class """
    def __init__(self, name):
        self.name = name
        self.nodes = []
        self.edges = []
        self.faces = []


    def addNodes(self, nodeList):
        for node in nodeList:
            self.nodes.append(node)


    def addEdges(self, edgeList):
        self.edges += edgeList


    def addFaces(self, faceList):
        self.faces += faceList


    def translate(self, axis, d):
        """ Add constant 'd' to the coordinate 'axis' of each node of a wireframe """
        for node in self.nodes:
            if axis == 'x':
                node[0] += d
            elif axis == 'y':
                node[1] += d
            elif axis == 'z':
                node[2] += d

    def scale(self, center, scale):
        """ Scale the wireframe from the centre of the screen """
        (centre_x, centre_y) = center
        for node in self.nodes:
            node[0] = centre_x + scale * (node[0] - centre_x)
            node[1] = centre_y + scale * (node[1] - centre_y)
            node[2] *= scale

    def findCentre(self):
        """ Find the centre of the wireframe. """
        num_nodes = len(self.nodes)
        meanX = sum(node[0] for node in self.nodes) / num_nodes
        meanY = sum(node[1] for node in self.nodes) / num_nodes
        meanZ = sum(node[2] for node in self.nodes) / num_nodes
        return (meanX, meanY, meanZ)

    def rotateZ(self, center, radians):
        (cx,cy,cz) = center
        for node in self.nodes:
            x      = node[0] - cx
            y      = node[1] - cy
            d      = math.hypot(y, x)
            theta  = math.atan2(y, x) + radians
            node[0] = cx + d * math.cos(theta)
            node[1] = cy + d * math.sin(theta)

    def rotateX(self, center, radians):
        (cx,cy,cz) = center
        for node in self.nodes:
            y      = node[1] - cy
            z      = node[2] - cz
            d      = math.hypot(y, z)
            theta  = math.atan2(y, z) + radians
            node[2] = cz + d * math.cos(theta)
            node[1] = cy + d * math.sin(theta)

    def rotateY(self, center, radians):
        (cx,cy,cz) = center
        for node in self.nodes:
            x      = node[0] - cx
            z      = node[2] - cz
            d      = math.hypot(x, z)
            theta  = math.atan2(x, z) + radians
            node[2] = cz + d * math.cos(theta)
            node[0] = cx + d * math.sin(theta)



class ProjectionViewer:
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
        self.nodeColour = (0,255,255)
        self.edgeColour = (255,255,255)
        self.faceColour = (0,0,255)
        self.nodeRadius = 2
        self.scaleFactor = 0.0025
        self.moveSpeed = 4.0
        self.rotateSpeed = 0.04
        self.running = False
        self._keysHeld = []
        self.displayNodes = True
        self.displayEdges = True
        self.displayFaces = True
        self.readFile()
        self.selectedObject = len(self.wireframes)



    def extract_edges_from_face(face_indices):
        edges = []
        count = len(face_indices)
        for i in range(count):
            v1 = face_indices[i]
            v2 = face_indices[(i + 1) % count]  # Wraps last vertex back to first
            edges.append(tuple(sorted((v1, v2))))
        return edges

## Example with your Cylinder face:
#print(extract_edges_from_face([1, 2, 4, 3]))
# Output: [(1, 2), (2, 4), (3, 4), (1, 3)]




    def readFile(self):
        """ Reads an XML-file and builds wireframes """
        if os.path.exists(self.path):
            print(f'Loading file "{self.path}"...')
        else:
            sys.exit('File path does not exist!')

        parser = parse(self.path)
        for obj in parser.childNodes[0].getElementsByTagName('object'):
            name = str(obj.getAttribute('id'))
            newWireframe = Wireframe(name)
            rawVertices = obj.getElementsByTagName('vertice')
            for x in rawVertices:
                vertice = []
                for count in [1,3,5]:
                    vertice.append(float(x.childNodes[count].firstChild.nodeValue))
                newWireframe.nodes.append(vertice)
            rawEdges = obj.getElementsByTagName('edge')
            for y in rawEdges:
                edge = []
                for count in [1,3]:
                    edge.append(int(y.childNodes[count].firstChild.nodeValue))
                newWireframe.edges.append(edge)
            rawFaces = obj.getElementsByTagName('face')
            for z in rawFaces:
                face = []
                for count in range(1, len(z.childNodes), 2):
                    face.append(int(z.childNodes[count].firstChild.nodeValue))
                newWireframe.faces.append(face)
            self._addWireframe(name, newWireframe)
        print(('  Found ' + str(len(self.wireframes)) + ' objects in file:'))
        for wf in self.wireframes:
            print('    "' + wf.name + '" with ' + str(len(wf.nodes)) + ' vertices')
            print(wf.nodes)
            print("------------------------------")
            print(wf.edges)
            print("------------------------------")
            print(wf.faces)


            sys.exit()






    def _addWireframe(self, name, wireframe):
        """ Add a named wireframe object. """
        self.wireframes.append(wireframe)


    def _getKeys(self):
        """ Registers which keys are held down and which are released, then moves view accordingly """
        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:                    # Escape
                    self.running = False
                else:
                    self._keysHeld.append(event.key)
            elif event.type == pygame.KEYUP:
                if event.key in self._keysHeld:
                    self._keysHeld.remove(event.key)

        # Process keys being held down...
        if pygame.K_z in self._keysHeld:     self._scaleObjects(1 - self.scaleFactor)        # Z
        if pygame.K_x in self._keysHeld:     self._scaleObjects(1 + self.scaleFactor)        # X
        if pygame.K_UP in self._keysHeld:    self._moveObjects('y', -self.moveSpeed)         # Up
        if pygame.K_DOWN in self._keysHeld:  self._moveObjects('y',  self.moveSpeed)         # Down
        if pygame.K_LEFT in self._keysHeld:  self._moveObjects('x',  self.moveSpeed)         # Left
        if pygame.K_RIGHT in self._keysHeld: self._moveObjects('x', -self.moveSpeed)         # Right
        if pygame.K_s in self._keysHeld:     self._rotateObjects('X', -self.rotateSpeed)     # S
        if pygame.K_w in self._keysHeld:     self._rotateObjects('X',  self.rotateSpeed)     # W
        if pygame.K_a in self._keysHeld:     self._rotateObjects('Y',  self.rotateSpeed)     # A
        if pygame.K_d in self._keysHeld:     self._rotateObjects('Y', -self.rotateSpeed)     # D
        if pygame.K_e in self._keysHeld:     self._rotateObjects('Z',  self.rotateSpeed)     # E
        if pygame.K_q in self._keysHeld:     self._rotateObjects('Z', -self.rotateSpeed)     # Q

        
    def _display(self):
        """ Draw the wireframes on the screen. """
        self.screen.fill(self.background)
        for wireframe in self.wireframes:
            if self.displayEdges:
                for n1, n2 in wireframe.edges:
                    pygame.draw.aaline(self.screen, self.edgeColour, wireframe.nodes[n1 - 1][:2], wireframe.nodes[n2 - 1][:2], 1)
            if self.displayNodes:
                for node in wireframe.nodes:
                    pygame.draw.circle(self.screen, self.nodeColour, (int(node[0]), int(node[1])), self.nodeRadius, 0)
            if self.displayFaces:
                for face in wireframe.faces:
                    nodeList = []
                    for node in face:
                        nodeList.append(wireframe.nodes[node - 1][:2])
                    pygame.draw.polygon(self.screen, self.faceColour, nodeList, 0)
        pygame.display.flip()


    def _findCommonCentre(self):
        """ Go through each wireframe, add up coordinates for centres, and divide up """
        centres = [wf.findCentre() for wf in self.wireframes]
        return tuple(sum(c[i] for c in centres) / len(centres) for i in range(3))


    def _moveObjects(self, axis, d):
        """ Move all wireframes along a given axis by d units. """
        if self.selectedObject == len(self.wireframes) : # All objects are selected
            for wireframe in self.wireframes:
                wireframe.translate(axis, d)
        else:
            self.wireframes[self.selectedObject].translate(axis, d)


    def _scaleObjects(self, scale):
        """ Scale all wireframes by a given scale, centred on the centre of the screen. """
        centre_x = self.width  / 2
        centre_y = self.height / 2
        if self.selectedObject == len(self.wireframes) : # All objects are selected
            for wireframe in self.wireframes:
                wireframe.scale((centre_x, centre_y), scale)
        else:
            self.wireframes[self.selectedObject].scale((centre_x, centre_y), scale)


    def _rotateObjects(self, axis, theta):
        """ Rotate one or all wireframe about their centre, along a given axis by a given angle. """
        if self.selectedObject == len(self.wireframes) : # All objects are selected
            for wireframe in self.wireframes:
                getattr(wireframe, 'rotate' + axis)(self.centre, theta)
        else:
            getattr(self.wireframes[self.selectedObject], 'rotate' + axis)(self.centre, theta)



    def run(self):
        """ Start the main loop from outside """
        print('Program running... press <ESC> to quit')
        self.commonCentre = self._findCommonCentre()
        self.running = True
        self._loop()


    def _loop(self):
        """ Main loop """
        while self.running:
            self._getKeys()
            self._display()
            clock.tick(60)
        print('\nDisplay closed...\n')
        pygame.quit()


# --- Main --------------------------------------

if __name__ == '__main__':
    pv = ProjectionViewer('ConeAndCircle.xml', (1200, 800))
    pv.run()

# --- Todo --------------------------------------



