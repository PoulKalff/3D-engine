#!/usr/bin/python3
import os
import sys
import math
import pygame
from pygame.time import Clock


# --- Variables ---------------------------------

pygame.init()
Version = 0.271       # Clean subdivision levels (1, 4, 16) without internal grid lines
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
        self.num_original_vertices = 0


    def extractEdges(self):
        edges = set()
        for face in self.faces:
            num_verts = len(face)
            for i in range(num_verts):
                v1 = face[i]
                v2 = face[(i + 1) % num_verts]      # Wraps the last vertex back to index 0
                edges.add(tuple(sorted((v1, v2))))  # Sort the pair so (4, 3) and (3, 4) are treated as the same edge
        self.edges = list(edges)


    def subdivide(self, levels=1):
        """ Opdeler firkantede flader: levels=0 (1 flade), levels=1 (4 flader), levels=2 (16 flader) """
        for _ in range(levels):
            new_faces = []
            edge_midpoints = {}

            def get_midpoint(i1, i2):
                key = tuple(sorted((i1, i2)))
                if key not in edge_midpoints:
                    v1, v2 = self.vertices[i1], self.vertices[i2]
                    mid = [(v1[0] + v2[0]) / 2, (v1[1] + v2[1]) / 2, (v1[2] + v2[2]) / 2]
                    self.vertices.append(mid)
                    edge_midpoints[key] = len(self.vertices) - 1
                return edge_midpoints[key]

            for face in self.faces:
                if len(face) == 4:
                    v0, v1, v2, v3 = face
                    m01 = get_midpoint(v0, v1)
                    m12 = get_midpoint(v1, v2)
                    m23 = get_midpoint(v2, v3)
                    m30 = get_midpoint(v3, v0)

                    # Centerpunkt i midten af firkanten
                    vc = [sum(self.vertices[v][i] for v in face) / 4 for i in range(3)]
                    self.vertices.append(vc)
                    mc = len(self.vertices) - 1

                    new_faces.append([v0, m01, mc, m30])
                    new_faces.append([m01, v1, m12, mc])
                    new_faces.append([mc, m12, v2, m23])
                    new_faces.append([m30, mc, m23, v3])
                else:
                    new_faces.append(face)

            self.faces = new_faces
 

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
        pygame.display.set_caption("PyGame 3D Engine")
        self.background = (10, 10, 50)
        self.wireframes = []
        self.vtList = []               # absolute lister, på tværst af alle objekter
        self.vnList = []               #   gaar noget imod arkitekturen, som opdeler alt andet i wireframes....? TODO, I guess....
        self.verticeColor = (0,255,255)
        self.edgeColor = (255,255,255)
        self.faceColor = (180, 170, 150)     # Lys sandsten giver meget tydeligere skygger end mørkeblå
        self.lightPos = [self.width / 2, self.height / 2 + 10,  8]
        lx, ly, lz = 0.4, 0.7, -0.6
        length = math.hypot(lx, ly, lz)
        self.lightDir = (lx / length, ly / length, lz / length)
        self.fov = 500  # Synsvidde / brændvidde (jo højere tal, jo mere "zoom")
        self.subdivideLevels = 0  # 0 = 1 flade, 1 = 4 flader, 2 = 16 flader
        self.scaleFactor = 0.025
        self.moveSpeed = 4.0
        self.rotateSpeed = 2
        self.displayVertices = True
        self.displayEdges = True
        self.displayFaces = True
        self.useProjection = True
        self.backfaceCulling = True
        self.displayGizmo = True
        self.timer = 0
        self.counter = 0
        self.running = False
        self._keysHeld = []
        self._createAxisGizmo()
        self.readFile(self.path)


    def readFile(self, filePath):
        """Load an OBJ file into one or more Wireframes."""
        if not os.path.exists(filePath):
            sys.exit(f'File path does not exist: {filePath}')
        current_name = 'object'
        prevVertices = 0             # All vertices in prev. objects must be subjected to deal with absolute nmbering in .OBJ files
        totalVertices = 0            # All vertices in prev. objects must be subjected to deal with absolute nmbering in .OBJ files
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
            wf.num_original_vertices = len(wf.vertices)
            wf.subdivide(self.subdivideLevels)
            print("Added object:", wf.name)
            print("   ", wf.num_original_vertices, "Original Vertices (", len(wf.vertices), "total)")
            print("   ", len(wf.edges), "Original Edges")
            print("   ", len(wf.faces), "Faces (subdivide level", self.subdivideLevels, ")")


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
                elif event.key == pygame.K_5:
                    self.backfaceCulling = not self.backfaceCulling
                elif event.key == pygame.K_6:
                    self.displayGizmo = not self.displayGizmo
                elif event.key == pygame.K_0:
                    self._levelView()
                elif event.key == pygame.K_w:                 # Move forward
                    self._moveObjects('Z', -100)
                elif event.key == pygame.K_s:                 # Move backward
                    self._moveObjects('Z', 100)
                elif event.key == pygame.K_q:                 # Turn 90 degrees left around camera
                    self._rotateObjects('Y', -90, self.width / 2, self.height / 2, 0)
                elif event.key == pygame.K_e:                 # Turn 90 degrees right around camera
                    self._rotateObjects('Y', 90, self.width / 2, self.height / 2, 0)
                elif event.key == pygame.K_a:                 # Sidestep one tile left
                    self._moveObjects('X', 100)
                elif event.key == pygame.K_d:                 # Sidestep one tile right
                    self._moveObjects('X', -100)
                else:
                    self._keysHeld.append(event.key)
            elif event.type == pygame.KEYUP:
                if event.key in self._keysHeld:
                    self._keysHeld.remove(event.key)

        # Process keys being held down...                                                    # CAMERA
        if ord("å") in self._keysHeld:     self._scaleObjects(-self.scaleFactor)             # 
        if ord("ø") in self._keysHeld:     self._scaleObjects(+self.scaleFactor)             # 
        if pygame.K_RIGHT in self._keysHeld: self._moveObjects('X',  self.moveSpeed)         # Right
        if pygame.K_LEFT in self._keysHeld:  self._moveObjects('X', -self.moveSpeed)         # Left
        if pygame.K_UP in self._keysHeld:    self._moveObjects('Y', -self.moveSpeed)         # Up
        if pygame.K_DOWN in self._keysHeld:  self._moveObjects('Y',  self.moveSpeed)         # Down
        if pygame.K_p in self._keysHeld:     self._moveObjects('Z', -self.moveSpeed * 5)     # Ryk tættere på
        if ord("æ") in self._keysHeld:       self._moveObjects('Z', +self.moveSpeed * 5)     # Ryk længere væk
        if pygame.K_k in self._keysHeld:     self._rotateObjects('X', -self.rotateSpeed)     # 
        if pygame.K_i in self._keysHeld:     self._rotateObjects('X',  self.rotateSpeed)     # 
        if pygame.K_j in self._keysHeld:     self._rotateObjects('Y',  self.rotateSpeed)     # 
        if pygame.K_l in self._keysHeld:     self._rotateObjects('Y', -self.rotateSpeed)     # 
        if pygame.K_o in self._keysHeld:     self._rotateObjects('Z',  self.rotateSpeed)     # 
        if pygame.K_u in self._keysHeld:     self._rotateObjects('Z', -self.rotateSpeed)     # 
                                                                                             # LIGHT
#        if pygame.K_i in self._keysHeld:     self.lightPos[1] += self.moveSpeed * 5   # Op
#        if pygame.K_k in self._keysHeld:     self.lightPos[1] -= self.moveSpeed * 5   # Ned
#        if pygame.K_j in self._keysHeld:     self.lightPos[0] -= self.moveSpeed * 5   # Venstre
#        if pygame.K_l in self._keysHeld:     self.lightPos[0] += self.moveSpeed * 5   # Højre
#        if pygame.K_u in self._keysHeld:     self.lightPos[2] -= self.moveSpeed * 5   # Tættere på
#        if pygame.K_o in self._keysHeld:     self.lightPos[2] += self.moveSpeed * 5   # Længere væk


    def _levelView(self):
        """ Retter banen i vater omkring kameraet (0° ændring hvis den allerede er i vater) """
        cam_x, cam_y, cam_z = self.width / 2, self.height / 2, 0

        # 1. Ret Z-hældning (roll)
        yx, yy, _ = self.axisGizmo.vertices[2]
        roll = math.degrees(math.atan2(yx, yy))
        roll_diff = ((roll + 45) % 90) - 45
        if abs(roll_diff) > 0.001:
            self._rotateObjects('Z', roll_diff, cam_x, cam_y, cam_z)

        # 2. Ret X-hældning (pitch)
        _, yy, yz = self.axisGizmo.vertices[2]
        pitch = math.degrees(math.atan2(yz, yy))
        pitch_diff = ((pitch + 45) % 90) - 45
        if abs(pitch_diff) > 0.001:
            self._rotateObjects('X', pitch_diff, cam_x, cam_y, cam_z)

        # 3. Ret Y-retning (yaw)
        xx, _, xz = self.axisGizmo.vertices[1]
        yaw = math.degrees(math.atan2(xz, xx))
        yaw_diff = ((yaw + 45) % 90) - 45
        if abs(yaw_diff) > 0.001:
            self._rotateObjects('Y', yaw_diff, cam_x, cam_y, cam_z)


    def _shadeColor(self, v0, v1, v2):
        """ Beregn lysstyrke med fakkel-effekt (vinkel + afstands-dæmpning) """
        # 1. Find fladens normal via krydsprodukt
        ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
        vx, vy, vz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]

        nx = vy * uz - vz * uy
        ny = vz * ux - vx * uz
        nz = vx * uy - vy * ux

        n_len = math.hypot(nx, ny, nz)
        if n_len == 0:
            return self.faceColor
        nx, ny, nz = nx / n_len, ny / n_len, nz / n_len

        # 2. Brug fladens midtpunkt i stedet for kun ét hjørne (v0)
        cx = (v0[0] + v1[0] + v2[0]) / 3.0
        cy = (v0[1] + v1[1] + v2[1]) / 3.0
        cz = (v0[2] + v1[2] + v2[2]) / 3.0

        lx = self.lightPos[0] - cx
        ly = self.lightPos[1] - cy
        lz = self.lightPos[2] - cz

        # l_len er den præcise afstand fra faklen til væggen!
        l_len = math.hypot(lx, ly, lz)
        if l_len == 0:
            return self.faceColor
        lx, ly, lz = lx / l_len, ly / l_len, lz / l_len

        # 3. Vinkel-lys (0.0 til 1.0)
        dot = max(0.0, nx * lx + ny * ly + nz * lz)

        # 4. Fakkel-rækkevidde: fuldt lys tæt på, fader ud over torch_range (f.eks. 600 enheder)
        torch_range = 600.0
        distance_factor = max(0.0, 1.0 - (l_len / torch_range))

        # Kombiner nærlys på sidevægge med direkte vinkellys
        intensity = 0.08 + (distance_factor ** 1.5) * (0.45 + 0.55 * dot)
        intensity = min(1.0, intensity)

        return (
            int(self.faceColor[0] * intensity),
            int(self.faceColor[1] * intensity),
            int(self.faceColor[2] * intensity),
        )


    def _createAxisGizmo(self):
        """ Opretter en lille 3D-akse-indikator (X=Rød, Y=Grøn, Z=Blå) """
        self.axisGizmo = Wireframe('gizmo')
        self.axisGizmo.vertices = [
            [0, 0, 0],    # Indeks 0: Centrum
            [40, 0, 0],   # Indeks 1: X-akse
            [0, 40, 0],   # Indeks 2: Y-akse
            [0, 0, 40]    # Indeks 3: Z-akse
        ]
        self.gizmoFont = pygame.font.SysFont('Arial', 14, bold=True)
        self.displayGizmo = True


    def _clipNearPlane(self, polygon, near=1.0):
        """ Klipper en 3D-flade ved kameraets near-plane (z = near) med Sutherland-Hodgman """
        if not polygon:
            return []

        clipped = []
        num_verts = len(polygon)

        for i in range(num_verts):
            curr_v = polygon[i]
            next_v = polygon[(i + 1) % num_verts]
            curr_inside = curr_v[2] >= near
            next_inside = next_v[2] >= near

            # Hvis nuværende punkt er foran linsen, beholder vi det
            if curr_inside:
                clipped.append(curr_v)

            # Hvis kanten krydser glaspladen (én inde, én ude), beregn skæringspunktet
            if curr_inside != next_inside:
                t = (near - curr_v[2]) / (next_v[2] - curr_v[2])
                ix = curr_v[0] + t * (next_v[0] - curr_v[0])
                iy = curr_v[1] + t * (next_v[1] - curr_v[1])
                clipped.append([ix, iy, near])

        return clipped



    def projection(self, v):
        """ Konverter et 3D-punkt [x, y, z] til 2D-skærmkoordinater med perspektiv """
        # Tillad punkter helt ned til near-plane (1.0) efter klipning
        if v[2] < 0.99:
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
            # 1. Beregn 2D-skærmpunkter til kanter og punkter
            if self.useProjection:
                projected = [self.projection(v) for v in wireframe.vertices]
            else:
                projected = [(v[0], self.height - v[1]) for v in wireframe.vertices]

            # 2. Tegn solide flader (Near Plane Clipping + Painter's Algorithm + Backface Culling + Flat Shading)
            if self.displayFaces:
                faces_with_depth = []
                for face in wireframe.faces:
                    poly_3d = [wireframe.vertices[v] for v in face]

                    if self.useProjection:
                        poly_3d = self._clipNearPlane(poly_3d, near=1.0)
                        if len(poly_3d) < 3:
                            continue
                        verticeList = [self.projection(v) for v in poly_3d]
                    else:
                        verticeList = [(v[0], self.height - v[1]) for v in poly_3d]

                    # Backface Culling: Tjek om fladen vender væk fra kameraet
                    if self.backfaceCulling:
                        p0, p1, p2 = verticeList[0], verticeList[1], verticeList[2]
                        cross = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
                        if cross >= 0:
                            continue

                    # Beregn farve ud fra de klippede 3D-punkter
                    shaded_color = self._shadeColor(poly_3d[0], poly_3d[1], poly_3d[2])

                    # Kombiner gennemsnitlig Z med tætteste hjørne (min_z) for bedre dybdesortering
                    avg_z = sum(v[2] for v in poly_3d) / len(poly_3d)
                    min_z = min(v[2] for v in poly_3d)
                    sort_z = (avg_z + min_z) / 2
                    faces_with_depth.append((sort_z, verticeList, shaded_color))

                # Sorter så højeste Z (længst væk) kommer først
                faces_with_depth.sort(key=lambda item: item[0], reverse=True)

                for avg_z, verticeList, shaded_color in faces_with_depth:
                    pygame.draw.polygon(self.screen, shaded_color, verticeList, 0)

            # 3. Tegn kun de originale yderkanter (tast 2) uden gitterstreger indeni væggene
            if self.displayEdges:
                for edge in wireframe.edges:
                    v1, v2 = edge
                    p1, p2 = projected[v1], projected[v2]
                    if p1 and p2:
                        pygame.draw.aaline(self.screen, self.edgeColor, p1, p2, 1)

            # 4. Tegn kun de originale hjørnepunkter (tast 1)
            if self.displayVertices:
                for p in projected[:wireframe.num_original_vertices]:
                    if p:
                        pygame.draw.circle(self.screen, self.verticeColor, (int(p[0]), int(p[1])), 2, 0)

        # Tegn den gule lyskilde i 3D-rummet
        light_2d = self.projection(self.lightPos) if self.useProjection else (self.lightPos[0], self.height - self.lightPos[1])
        if light_2d:
            lx_2d, ly_2d = int(light_2d[0]), int(light_2d[1])
            pygame.draw.circle(self.screen, (255, 230, 50), (lx_2d, ly_2d), 10, 0)
            pygame.draw.circle(self.screen, (255, 255, 200), (lx_2d, ly_2d), 4, 0)

        # 5. Tegn 3D-akse-indikator (X=Rød, Y=Grøn, Z=Blå) fast i nederste venstre hjørne
        if self.displayGizmo:
            gx, gy = 70, self.height - 70
            axes_info = [
                (1, (255, 60, 60),  'X'),
                (2, (60, 255, 60),  'Y'),
                (3, (80, 140, 255), 'Z')
            ]
            for idx, color, label in axes_info:
                vx, vy, _ = self.axisGizmo.vertices[idx]
                end_pos = (int(gx + vx), int(gy - vy))
                pygame.draw.line(self.screen, color, (gx, gy), end_pos, 2)
                text = self.gizmoFont.render(label, True, color)
                self.screen.blit(text, (end_pos[0] + 4, end_pos[1] - 8))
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


    def _rotateObjects(self, axis, degrees, x = None, y = None, z = None):
        radians = math.radians(degrees)
        for wireframe in self.wireframes:              # Rotate all wireframes, one by one
            if x is None:
                wfCenter = wireframe.findCentre()
            else:
                wfCenter = (x, y, z)
            wireframe.rotate(axis, radians, wfCenter)
        self.axisGizmo.rotate(axis, radians, (0, 0, 0))


    def animate(self, tick = 100):
        # Turn the Dungeon to starting position
        if self.timer >= tick and self.counter < 40 :
            self.timer -= tick
            if self.counter < 30:
                self._rotateObjects("Y", -2.3)
                self._rotateObjects("X", -2.3)
                self._rotateObjects("Z", 2.3)
                self._moveObjects('Y', 2)
                self._moveObjects('X', 12.3)
            else:
                self._moveObjects('Z', -60)
            if self.counter == 39:
                self._levelView()
                self._moveObjects('Z', -60)
            self.counter += 1


    def run(self):
        """ Start the main loop from outside """
        print('Program running... press <ESC> to quit')
        # place dungeon in view
        self._rotateObjects("X", 270)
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
    objEngine.displayVertices = False
    objEngine.backfaceCulling = False
    objEngine.run()


# --- Todo --------------------------------------

# - Mouse control
# - Real camera... whatever that is
