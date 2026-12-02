import pygame
from pygame.locals import *
from sys import exit
import math

from ObjectReader import read_obj
from CartesianElements import Element
from Mesh import Mesh



pygame.init()
screen = pygame.display.set_mode((800, 800))
font = pygame.font.Font()
drawn_positions = []
drawn_connections = []
new_connection_start = []
new_connection_active = False
selected_mesh = None
selected_vertex = None
selected_connection = None
l_mouse_pressed = False
r_mouse_pressed = False
last_mouse_pos = None
casteljau_active = False
bernstein_active = False
x_offset = 400
y_offset = 400
selected_t = 0.5

# mesh_list = [read_obj("./assets/Curve_1.obj"), Mesh([Element([3, 0, 1]), Element([1, 3, 1])], [(1, 2)])]
mesh_list = [Mesh([Element([0, 10, 1]), Element([8, 8, 1]), Element([10, 0, 1])], [(1, 2), (2, 3)])]
support_meshes = []


SCALE_FACTOR = 10
SCALE_STEP = 1.75
MAX_SCALE_FACTOR = 30.0
MIN_SCALE_FACTOR = 1.0
GRID_STEP = 5
T_STEP = 0.1

POINT_RADIUS = 5
BACKGROUND_COLOR = (255, 255, 255)
POINT_COLOR = (0, 0, 0)
SELECTED_COLOR = (255, 0, 0)
CONNECTION_CLICKSPOT_RADIUS = 10



def euclidean_distance(a: tuple, b: tuple):
    return math.sqrt((b[0] - a[0])**2 + (b[1] - a[1])**2)


# create new mesh at position (screen coordinates)
def create_mesh(p):
    p = [(p[0] - x_offset) / SCALE_FACTOR, (((p[1]) - y_offset) / SCALE_FACTOR) * -1, 1]
    mesh_list.append(Mesh([Element(p)]))


def create_vertex(mesh, p):
    p = [(p[0] - x_offset) / SCALE_FACTOR, (((p[1]) - y_offset) / SCALE_FACTOR) * -1, 1]
    mesh_list[mesh].vertices.append(Element(p))

def delete_connection(mesh, connection):
    mesh_list[mesh].connections.pop(connection)


def focus_mesh(index):
    global x_offset, y_offset
    if index >= len(mesh_list):
        return
    coordinates = [n for one_dim in drawn_positions[index] for n in one_dim]
    x = [x - x_offset for x in coordinates[0::2]]
    y = [y - y_offset for y in coordinates[1::2]]
    midpoint = [-(max(x) + min(x))/2 + 400, -(max(y) + min(y))/2 + 400]
    print(midpoint)
    for i in range(0, len(drawn_positions[index])):
        drawn_positions[index][i][0] += midpoint[0] - 400
        drawn_positions[index][i][1] += midpoint[1] - 400
        mesh_list[index].vertices[i].value = [(drawn_positions[index][i][0] - x_offset) / SCALE_FACTOR, (((drawn_positions[index][i][1]) - y_offset) / SCALE_FACTOR) * -1, 1]


def de_casteljau(mesh_index, t):
    mesh = mesh_list[mesh_index]
    # mesh.supports = []
    iterations = len(mesh_list[selected_mesh].vertices) - 1
    support_points = []

    if -1 <= t <= 2:
        relevant = list(mesh.vertices)
        for iteration in range(iterations):
            new_points = []
            for vertex in range(1, len(relevant)):
                p1 = relevant[vertex].value
                p2 = relevant[vertex - 1].value
                new_point = [
                    (1-t) * p1[0] + t * p2[0],
                    (1-t) * p1[1] + t * p2[1],
                    1
                ]

                new_point = Element(new_point)
                new_points.append(new_point)
                support_points.append(new_point)
            relevant = new_points
    return support_points


def binomial_coefficient(n, k):
    if 0 <= k <= n: return math.factorial(n) // (math.factorial(k) * math.factorial(n-k))
    else:           return 0


def bernstein(mesh_index, t):
    mesh = mesh_list[mesh_index]
    n = len(mesh.vertices) - 1

    weights = [binomial_coefficient(n, i) * (t ** i) * ((1 - t) ** (n - i)) for i in range(n + 1)]
    coordinate = [mesh.vertices[i] * weights[i] for i in range(len(mesh.vertices))]
    res = Element([0, 0, 0])
    for c in coordinate:
        res += c
    return res


run = True
while run:
    """
    -------------------------EVENTS-------------------------
    """
    for event in pygame.event.get():
        if event.type == QUIT:
            run = False
        if event.type == pygame.KEYDOWN:
            if event.key == K_PLUS:
                SCALE_FACTOR = min(MAX_SCALE_FACTOR, SCALE_FACTOR * SCALE_STEP)
            if event.key == K_MINUS:
                SCALE_FACTOR = max(MIN_SCALE_FACTOR, SCALE_FACTOR / SCALE_STEP)
            if event.key == K_m:
                create_mesh(pygame.mouse.get_pos())
            if event.key == K_n:
                if selected_mesh is not None:
                    create_vertex(selected_mesh, pygame.mouse.get_pos())
            if event.key == K_c:
                if selected_mesh is not None and selected_vertex is not None:
                    new_connection_active = not new_connection_active
                    new_connection_start = [selected_mesh, selected_vertex]
            if event.key == K_BACKSPACE:
                if selected_mesh is not None and selected_connection is not None:
                    delete_connection(selected_mesh, selected_connection)
                if selected_mesh is not None and selected_vertex is not None:
                    mesh_list[selected_mesh].delete_vertex(selected_vertex)
                    if len(mesh_list[selected_mesh].vertices) == 0:
                        mesh_list.pop(selected_mesh)
            if event.key in range(49, 57):
                focus_mesh(event.key - 49)
            if event.key == K_d:
                bernstein_active = False
                casteljau_active = not casteljau_active
            if event.key == K_h:
                selected_t = max(-1, selected_t - T_STEP)
            if event.key == K_j:
                selected_t = min(2, selected_t + T_STEP)
            if event.key == K_b:
                casteljau_active = False
                bernstein_active = not bernstein_active


        mouse_buttons = pygame.mouse.get_pressed()
        if mouse_buttons[0]:
            if not l_mouse_pressed:
                mouse_pos = pygame.mouse.get_pos()
                v_min_distance, c_min_distance = 0, 0
                v_min_index, c_min_index = 0, 0
                v_mesh, c_mesh = None, None
                for i in range(0, len(drawn_positions)):
                    distances = [euclidean_distance(mouse_pos, x) for x in drawn_positions[i]]
                    v_min_distance = min(distances)
                    v_min_index = distances.index(v_min_distance)
                    if v_min_distance <= POINT_RADIUS * 2:
                        v_mesh = i
                        break

                for i in range(0, len(drawn_connections)):
                    distances = [euclidean_distance(mouse_pos, x) for x in drawn_connections[i]]
                    if len(distances) > 0:
                        c_min_distance = min(distances)
                        c_min_index = distances.index(c_min_distance)
                        if c_min_distance <= CONNECTION_CLICKSPOT_RADIUS * 2:
                            c_mesh = i
                            break

                if v_min_distance <= POINT_RADIUS * 2 and v_mesh is not None:
                    print(f"selected mesh {v_mesh}, vertex {v_min_index}")
                    selected_mesh = v_mesh
                    selected_vertex = v_min_index
                    selected_connection = None
                elif c_min_distance <= CONNECTION_CLICKSPOT_RADIUS * 2 and c_mesh is not None:
                    print(f"selected mesh {c_mesh}, connection {c_min_index}")
                    selected_mesh = c_mesh
                    selected_connection = c_min_index
                    selected_vertex = None
                else:
                    selected_mesh = None
                    selected_vertex = None
                    selected_connection = None

                if new_connection_active and selected_mesh == new_connection_start[0] and selected_vertex != new_connection_start[1]:
                    conn = (new_connection_start[1] + 1, selected_vertex + 1)
                    if conn not in mesh_list[selected_mesh].connections and conn[::-1] not in mesh_list[selected_mesh].connections:
                        mesh_list[selected_mesh].connections.append((new_connection_start[1] + 1, selected_vertex + 1))

                new_connection_start = []
                new_connection_active = False

                l_mouse_pressed = True
            elif selected_mesh is not None and selected_vertex is not None:
                x_diff = pygame.mouse.get_pos()[0] - last_mouse_pos[0]
                y_diff = pygame.mouse.get_pos()[1] - last_mouse_pos[1]
                screen_pos = drawn_positions[selected_mesh][selected_vertex]
                screen_pos[0] += x_diff
                screen_pos[1] += y_diff
                mesh_list[selected_mesh].vertices[selected_vertex].value = [(drawn_positions[selected_mesh][selected_vertex][0] - x_offset) / SCALE_FACTOR, (((drawn_positions[selected_mesh][selected_vertex][1]) - y_offset) / SCALE_FACTOR) * -1, 1]
                mesh_list[selected_mesh].supports = []
            last_mouse_pos = pygame.mouse.get_pos()
        elif l_mouse_pressed:
            l_mouse_pressed = False

        if not mouse_buttons[2]:
            if r_mouse_pressed:
                r_mouse_pressed = False
        else:
            if not r_mouse_pressed:
                r_mouse_pressed = True
            else:
                x_diff = pygame.mouse.get_pos()[0] - last_mouse_pos[0]
                y_diff = pygame.mouse.get_pos()[1] - last_mouse_pos[1]
                x_offset += x_diff
                y_offset += y_diff
            last_mouse_pos = pygame.mouse.get_pos()


    """
    -------------------------DRAWING-------------------------
    """
    screen.fill(BACKGROUND_COLOR)

    axis_color = (200, 200, 200)

    line_length = 12
    max_world_zoom = int(400 / SCALE_FACTOR)
    start_world = (max_world_zoom // GRID_STEP) * GRID_STEP
    step_world = 10

    pygame.draw.line(screen, axis_color, (0, y_offset), (800, y_offset), 1)
    pygame.draw.line(screen, axis_color, (x_offset, 0), (x_offset, 800), 1)

    for i in range(-start_world, start_world + 1, GRID_STEP):
        screen_x = x_offset + (i * SCALE_FACTOR)
        pygame.draw.line(screen, axis_color, (screen_x, y_offset + line_length), (screen_x, y_offset - line_length), 1)
        label = str(i)
        text_surface = font.render(label,True, axis_color)
        screen.blit(text_surface, (screen_x - 10, y_offset + line_length + 2))

    for i in range(-start_world, start_world, GRID_STEP):
        if i != 0:
            screen_y = y_offset + (i * SCALE_FACTOR * -1)

            pygame.draw.line(screen, axis_color, (x_offset - line_length,  screen_y), (x_offset + line_length, screen_y), 1)
            label = str(i)
            text_surface = font.render(label,True, axis_color)
            screen.blit(text_surface, (x_offset + line_length + 5, screen_y - 7))

    drawn_positions = []
    drawn_connections = []
    for m in range(0, len(mesh_list)):
        mesh_connections = []
        for i in range(0, len(mesh_list[m].connections)):
            pos1 = (mesh_list[m].vertices[mesh_list[m].connections[i][0] - 1].value[0] * SCALE_FACTOR + x_offset, (mesh_list[m].vertices[mesh_list[m].connections[i][0] - 1].value[1] * -1) * SCALE_FACTOR + y_offset)
            pos2 = (mesh_list[m].vertices[mesh_list[m].connections[i][1] - 1].value[0] * SCALE_FACTOR + x_offset, (mesh_list[m].vertices[mesh_list[m].connections[i][1] - 1].value[1] * -1) * SCALE_FACTOR + y_offset)
            if m == selected_mesh and i == selected_connection:
                pygame.draw.line(screen, SELECTED_COLOR, pos1, pos2, 3)
            else:
                pygame.draw.line(screen, POINT_COLOR, pos1, pos2, 3)
            mesh_connections.append([(pos1[0] + pos2[0])/2, (pos1[1] + pos2[1])/2])
        drawn_connections.append(mesh_connections)



        mesh_positions = []
        for i in range(0, len(mesh_list[m].vertices)):
            pos = (mesh_list[m].vertices[i].value[0] * SCALE_FACTOR + x_offset, (mesh_list[m].vertices[i].value[1] * -1) * SCALE_FACTOR + y_offset)
            if m == selected_mesh and i == selected_vertex:
                pygame.draw.circle(screen, SELECTED_COLOR, pos, POINT_RADIUS)
            else:
                pygame.draw.circle(screen, POINT_COLOR, pos, POINT_RADIUS)
            mesh_positions.append(list(pos))
        drawn_positions.append(mesh_positions)

        for i in range(0, len(mesh_list[m].supports)):
            pos = (mesh_list[m].supports[i].value[0] * SCALE_FACTOR + x_offset, (mesh_list[m].supports[i].value[1] * -1) * SCALE_FACTOR + y_offset)
            if m == selected_mesh and i == selected_vertex:
                pygame.draw.circle(screen, SELECTED_COLOR, pos, POINT_RADIUS)
            else:
                pygame.draw.circle(screen, POINT_COLOR, pos, POINT_RADIUS)

        if selected_mesh is not None:
            if len(mesh_list[selected_mesh].vertices) >= 2:
                if casteljau_active:
                    for t in [x/100 for x in range(-100, 201)]: # range function for floats
                        current = de_casteljau(selected_mesh, t)
                        if t > -1:
                            pygame.draw.line(screen, SELECTED_COLOR, (last[-1].value[0] * SCALE_FACTOR + x_offset, (last[-1].value[1] * -1) * SCALE_FACTOR + y_offset), (current[-1].value[0] * SCALE_FACTOR + x_offset, (current[-1].value[1] * -1) * SCALE_FACTOR + y_offset), 2)
                        last = current.copy()

                        for p in de_casteljau(selected_mesh, selected_t):
                            pos = (p.value[0] * SCALE_FACTOR + x_offset, (p.value[1] * -1) * SCALE_FACTOR + y_offset)
                            pygame.draw.circle(screen, POINT_COLOR, pos, POINT_RADIUS)

                elif bernstein_active:
                    for t in [x/100 for x in range(0, 101)]:
                        # bernstein(selected_mesh, t)
                        current = bernstein(selected_mesh, t)
                        if t > 0:
                            pygame.draw.line(screen, SELECTED_COLOR, (last.value[0] * SCALE_FACTOR + x_offset, (last.value[1] * -1) * SCALE_FACTOR + y_offset), (current.value[0] * SCALE_FACTOR + x_offset, (current.value[1] * -1) * SCALE_FACTOR + y_offset), 2)
                        last = current



    pygame.display.update()

pygame.quit()
exit()