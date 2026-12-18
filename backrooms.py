import pygame
import time
import camera_script
import map_maker
import math
import pathfinding

run = True
pygame.init()
screenW = 900
screenH = 600
screen = pygame.display.set_mode([screenW, screenH])
dt = 0
last_time = 0
black = (0, 0, 0)
player_spawn_point = (0, 0)
light_hum_volume = 0.3
tv_static_volume = 0.4
tv_static_is_playing = False

########## SFX ##########
walking_sound_carpet = pygame.mixer.Sound("Sounds/carpet_footsteps_walking.wav")
walking_sound_carpet.set_volume(0.4)
running_sound_carpet = pygame.mixer.Sound("Sounds/carpet_footsteps_running.wav")
running_sound_carpet.set_volume(0.4)
walking_sound_tiles = pygame.mixer.Sound("Sounds/dark_tile_footsteps_walking.wav")
walking_sound_tiles.set_volume(0.4)
running_sound_tiles = pygame.mixer.Sound("Sounds/dark_tile_footsteps_running.wav")
running_sound_tiles.set_volume(0.5)
tv_static_sound = pygame.mixer.Sound("Sounds/tv_static.wav")
tv_static_sound.set_volume(tv_static_volume)

##########  CLASSES  ##########

class move_object(pygame.sprite.Sprite):
    def __init__(self, starting_pos, image_path="SpriteImages/Default.png"):
        super().__init__()
        self.pos = pygame.math.Vector2(starting_pos[0], starting_pos[1])
        self.image = pygame.image.load(image_path).convert_alpha()
        self.base_image = self.image
        self.hitbox_rect = self.base_image.get_rect(center = self.pos)
        self.rect = self.hitbox_rect.copy()
        self.old_rect = self.hitbox_rect.copy()

        self.direction = pygame.math.Vector2(0, 0)
        self.speed = 50

        self.is_colliding = False
        self.local_rects = {}
        self.allow_collisions = True

    def define_collision_list(self, sprite_list):
        for sprite in sprite_list:
            if sprite != self:
                self.local_rects[sprite] = sprite.hitbox_rect
    
    def check_collision(self, direction):
        collision_list = self.hitbox_rect.collidedictall(self.local_rects)
        if len(collision_list) > 0:
            self.is_colliding = True
            if direction == 'horizontal':
                for sprite, rect in collision_list:
                        # If collision on the right
                        if self.hitbox_rect.right >= rect.left and self.old_rect.right <= sprite.old_rect.left:
                            self.hitbox_rect.right = rect.left
                            self.pos.x = self.hitbox_rect.centerx
                        
                        # if self == player and sprite in obstacles:
                        #     print("horz  left 1|| old wall right:", sprite.old_rect.right, "| old player left:", self.old_rect.left, "|| new wall right:", rect.right, "| new player left:", self.hitbox_rect.left)

                        # If collision on the left
                        if self.hitbox_rect.left <= rect.right and self.old_rect.left >= sprite.old_rect.right:
                            self.hitbox_rect.left = rect.right 
                            self.pos.x = self.hitbox_rect.centerx
                        
                        # if self == player and sprite in obstacles:
                        #     print("horz left 2|| old wall right:", sprite.old_rect.right, "| old player left:", self.old_rect.left, "|| new wall right:", rect.right, "| new player left:", self.hitbox_rect.left, "\n")

            if direction == 'vertical':
                for sprite, rect in collision_list:
                    #if self == player:
                        #print("vert colliding with:", sprite)
                    # If collision on the bottom
                    if self.hitbox_rect.bottom >= rect.top and self.old_rect.bottom <= sprite.old_rect.top:
                        self.hitbox_rect.bottom = rect.top 
                        self.pos.y = self.hitbox_rect.centery
                    
                    #print("self old right:", self.old_rect.right, "|other old left:", self.old_rect.left)
                    # If collision on the top
                    if self.hitbox_rect.top <= rect.bottom and self.old_rect.top >= sprite.old_rect.bottom:
                        self.hitbox_rect.top = rect.bottom
                        self.pos.y = self.hitbox_rect.centery
        else:
            self.is_colliding = False

    def modify_pos_x(self, x):
        """Adds the input x value to the x position."""
        self.pos.x += x
        self.hitbox_rect.center = self.pos
        self.rect.center = self.pos
    
    def modify_pos_y(self, y):
        """Adds the input y value to the y position."""
        self.pos.y += y
        self.hitbox_rect.center = self.pos
        self.rect.center = self.pos
    
    def update(self):
        self.old_rect = self.hitbox_rect.copy()

        self.modify_pos_x(self.direction.x*self.speed*dt)
        if self.allow_collisions:
            self.check_collision('horizontal')
        self.modify_pos_y(self.direction.y*self.speed*dt)
        if self.allow_collisions:
            self.check_collision('vertical')

class bird(move_object):
    def __init__(self, startingPos):
        super().__init__(startingPos, "SpriteImages/bird_top_down.png")
        self.hitbox_rect.width = 16
        self.hitbox_rect.height = 16
        self.speed = 100
        self.playing_walking_sound = False
        self.playing_running_sound = False
        self.is_walking = False
        self.is_running = False
        self.interactable_objects = []
        self.interacting = False
        self.has_exit_key = False
        self.time_since_door_message = 0

    def update(self):
        self.check_controls()
        super().update()
        self.rotate_to_mouse()
        self.sound_manager()
    
    def move_to_pos(self, pos):
        self.pos = pos
        self.hitbox_rect.center = pos
        self.rect = self.hitbox_rect.copy()
        self.old_rect = self.hitbox_rect.copy()
    
    def interactable_objects_UI(self, camera):
        for object in self.interactable_objects:
            #print("object pos:", object.pos, "| player pos:", self.pos, "| dist:", pygame.Vector2.distance_to(self.pos, object.pos))
            if pygame.Vector2.distance_to(self.pos, object.pos) < 100:
                object_mask = pygame.mask.from_surface(object.image)
                object_pos_adjusted = (((object.pos[0])-camera.offset.x)*camera.zoom_level, ((object.pos[1])-camera.offset.y)*camera.zoom_level)
                offset = 52
                object_outline = [(((p[0] + object.pos[0])-camera.offset.x)*camera.zoom_level-offset, 
                                   ((p[1] + object.pos[1])-camera.offset.y)*camera.zoom_level-offset) for p in object_mask.outline()]
                #object_outline = [(p[0] + object_pos_adjusted[0], p[1] + object_pos_adjusted[1]) for p in object_mask.outline()]
                #print("objects outline:", object_outline)
                pygame.draw.lines(screen, (0, 255, 0), False, object_outline, 3)
                if not object.has_been_interacted_with:
                    font = pygame.font.SysFont("cambria", 30)
                    text = font.render("Press 'E' to interact", True, (100, 255, 80))
                    text_pos = (object_pos_adjusted[0]-offset, object_pos_adjusted[1]-offset)
                    rect_offset_x = 135
                    rect_offset_y = 30
                    pygame.draw.rect(screen, "grey", pygame.Rect(text_pos[0] - rect_offset_x, text_pos[1] - rect_offset_y, 275, 64))
                    text_rect = text.get_rect(center=text_pos)
                    screen.blit(text, text_rect)
                if self.interacting:
                    if not object.has_been_interacted_with:
                        object.has_been_interacted_with = True
                    if object.name == "exit_door":
                        if self.has_exit_key:
                            object.action(self)
                        else:
                            self.time_since_door_message = time.time()
                    elif object.name == "key_card":
                        object.action(self)
            if time.time() - self.time_since_door_message < 5:
                self.blit_top_screen_text("It appears the door needs a key card to open.")

    def blit_top_screen_text(self, text_string):
        font = pygame.font.SysFont("cambria", 30)
        text = font.render(text_string, True, (100, 255, 80))
        rect_height = 64
        text_pos = (screenW/2, rect_height/2)
        text_rect = text.get_rect(center=text_pos)
        screen.blit(text, text_rect)

    def sound_manager(self):
        """Manages the sound effects for the player."""
        if self.pos.x < map_maker.danger_section_start_pos[0]:
            if walking_sound_tiles.get_num_channels() > 0:
                walking_sound_tiles.stop()
                walking_sound = walking_sound_carpet
                walking_sound.play(-1)
            elif running_sound_tiles.get_num_channels() > 0:
                running_sound_tiles.stop()
                running_sound = running_sound_carpet
                running_sound.play(-1)
            else:
                walking_sound = walking_sound_carpet
                running_sound = running_sound_carpet
        else:
            if walking_sound_carpet.get_num_channels() > 0:
                walking_sound_carpet.stop()
                walking_sound = walking_sound_tiles
                walking_sound.play(-1)
            if running_sound_carpet.get_num_channels() > 0:
                running_sound_carpet.stop()
                running_sound = running_sound_tiles
                running_sound.play(-1)
            else:
                walking_sound = walking_sound_tiles
                running_sound = running_sound_tiles
        if self.is_walking:
            if not self.playing_walking_sound:
                walking_sound.play(-1)
                self.playing_walking_sound = True
        elif self.playing_walking_sound:
            walking_sound.stop()
            self.playing_walking_sound = False
        if self.is_running:
            if not self.playing_running_sound:
                running_sound.play(-1)
                self.playing_running_sound = True
        elif self.playing_running_sound:
            running_sound.stop()
            self.playing_running_sound = False

    def check_controls(self):
        keys = pygame.key.get_pressed()
        self.direction.x = 0
        self.direction.y = 0

        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.direction.x = -1
            self.is_walking = True

        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.direction.x = 1
            self.is_walking = True

        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.direction.y = -1
            self.is_walking = True
 
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.direction.y = 1
            self.is_walking = True
        
        if keys[pygame.K_e]:
            self.interacting = True
        else:
            self.interacting = False
        
        if keys[pygame.K_LSHIFT]:
            self.speed = 200
            if self.direction.length() > 0:
                self.is_running = True
            self.is_walking = False
        else:
            self.speed = 100
            self.is_running = False
        self.direction = self.direction.normalize() if self.direction.length() > 0 else pygame.math.Vector2(0, 0) 
        if self.direction.length() == 0:
            self.is_walking = False
            self.is_running = False
    
    def rotate_to_mouse(self):
        x = self.hitbox_rect.centerx 
        y = self.hitbox_rect.centery 
        Mx, My = pygame.mouse.get_pos()
        Mx /= camera.zoom_level
        My /= camera.zoom_level
        xDist = (Mx - x) + camera.offset.x 
        yDist = (My - y) + camera.offset.y 
        self.lookDirection = pygame.math.Vector2(xDist, yDist)
        self.lookDirection = self.lookDirection.normalize()
        self.angle = math.degrees(math.atan2(yDist, xDist)) + 90
        self.image = pygame.transform.rotate(self.base_image, -self.angle)
        self.rect = self.image.get_rect(center = self.hitbox_rect.center)
        #startPosX = (self.hitbox_rect.centerx - camera.offset.x) * camera.zoom_level
        #startPosY = (self.hitbox_rect.centery - camera.offset.y) * camera.zoom_level
        #pygame.draw.line(screen, "green", (startPosX, startPosY), (startPosX + self.lookDirection.x * 20, startPosY + self.lookDirection.y * 20)) 
        
class monster(move_object):
    def __init__(self, startingPos, path_finder, target_object):
        super().__init__(startingPos, "SpriteImages/bird_top_down.png")
        self.hitbox_rect.width = 16
        self.hitbox_rect.height = 16
        self.speed = 100
        self.pathTarget = None
        self.timeSincePathfind = 0 # Records the time since the last path find operation
        self.pathfindRate = 0.2 # Controls how often the survivor can pathfind in seconds
        self.path_find = path_finder
        self.target = target_object
        self.override = False

    def FollowPath(self):
        # Removes a cell from the path list if collided with
        if len(self.path_find.path) == 1 or self.override:
            self.pathTarget = self.target
        else:
            self.pathTarget = self.path_find.path[0]
            if self.hitbox_rect.colliderect(self.path_find.path[0].rect):
                self.path_find.path.remove(self.path_find.path[0]) 
                self.pathTarget = self.path_find.path[0]   
    
    def RotateToTarget(self):
        # Rotates the survivor to the target object, but moves it towards the path target
        # The path target is generally the A* path
        x = (self.hitbox_rect.centerx - camera.offset.x) * camera.zoom_level
        y = (self.hitbox_rect.centery - camera.offset.y) * camera.zoom_level
        Tx, Ty = self.target.rect.center
        pTx, pTy = self.pathTarget.rect.center
        Tx = (Tx - camera.offset.x) * camera.zoom_level
        Ty = (Ty - camera.offset.y) * camera.zoom_level
        pTx = (pTx - camera.offset.x) * camera.zoom_level
        pTy = (pTy - camera.offset.y) * camera.zoom_level
        xDist = Tx - x
        yDist = Ty - y
        xpDist = pTx - x
        ypDist = pTy - y
        self.lookDirection = pygame.math.Vector2(xDist, yDist)
        if xDist != 0 or yDist != 0:
            self.lookDirection = self.lookDirection.normalize()
        #startPosX = (self.hitboxRect.centerx - camera.offset.x) * camera.zoom_level
        #startPosY = (self.hitboxRect.centery - camera.offset.y) * camera.zoom_level
        #pygame.draw.line(screen, "red", (startPosX, startPosY), (startPosX + self.lookDirection.x * 20, startPosY + self.lookDirection.y * 20)) 
        self.moveAngle = math.degrees(math.atan2(ypDist, xpDist))  
        self.angle = math.degrees(math.atan2(yDist, xDist))  
        velX = self.speed * math.cos(math.radians(self.moveAngle))
        velY = self.speed * math.sin(math.radians(self.moveAngle))
        self.direction = pygame.math.Vector2(velX, velY)
        self.image = pygame.transform.rotate(self.base_image, -self.angle - 90)
        self.rect = self.image.get_rect(center = self.hitbox_rect.center)
        self.rect.center = self.hitbox_rect.center
    
    def update(self):
        super().update()
        if (time.time() - self.timeSincePathfind) >= self.pathfindRate and not self.override:
            self.path_find.Pathfind(self.hitbox_rect, self.target.hitbox_rect)
            #cProfile.runctx('self.pathFind.Pathfind(self.hitbox_rect, self.target.hitbox_rect)', globals(), locals(), sort='cumtime')
            self.override = self.path_find.override
            self.timeSincePathfind = time.time()
        else:
            show_path_sprites.empty()

        if len(self.path_find.path) > 0:
            self.FollowPath()
        else:
            self.pathTarget = self.target

        self.RotateToTarget()
        print("monster pos:", self.pos, "| player pos:", player.pos)

########### FUNCTIONS ###########

def update_sprites(sprite_group):
    for sprite in sprite_group:
        sprite.update()

def is_on_screen(position):
    screenPosX = position[0] 
    screenPosY = position[1] 
    #print("offset:", (camera.offset.x, camera.offset.y))
    screenWLimit = (screenW/camera.zoom_level) + camera.offset.x 
    screenHLimit = (screenH/camera.zoom_level) + camera.offset.y 
    if (screenPosX <= screenWLimit and screenPosX >= (screenWLimit-screenW)) and (screenPosY <= screenHLimit and screenPosY >= (screenHLimit-screenH)):
        return True
    else:
        return False

def draw_sprites(sprite_group, screen, offset, zoom_level):
    for sprite in sprite_group:
        if sprite not in object_list:
            if is_on_screen(sprite.pos):
                drawn_rect = sprite.rect.copy()
                drawn_rect.width = sprite.rect.width * zoom_level
                drawn_rect.height = sprite.rect.height * zoom_level
                screen.blit(pygame.transform.scale(sprite.image, (sprite.image.get_rect().w*zoom_level, sprite.image.get_rect().h*zoom_level)), 
                            ((drawn_rect.x - offset.x)*zoom_level, (drawn_rect.y - offset.y)*zoom_level))
        else:
            drawn_rect = sprite.rect.copy()
            drawn_rect.width = sprite.rect.width * zoom_level
            drawn_rect.height = sprite.rect.height * zoom_level
            screen.blit(pygame.transform.scale(sprite.image, (sprite.image.get_rect().w*zoom_level, sprite.image.get_rect().h*zoom_level)), 
                        ((drawn_rect.x - offset.x)*zoom_level, (drawn_rect.y - offset.y)*zoom_level))

def reduce_lights_volume():
    """Reduces the volume of the lights hum sound when the player enters the dangerous section according
    to the player distance from the entrance to the section."""
    if player.pos.x >= map_maker.danger_section_start_pos[0]:
        max_distance = 550
        distance_to_start = pygame.Vector2.distance_to(player.pos, map_maker.danger_section_start_pos)
        if distance_to_start < max_distance:
            volume = (1 - (distance_to_start / max_distance)) * light_hum_volume
            pygame.mixer.music.set_volume(volume)

def reduce_tv_static_volume():
    """Reduces the volume of the TV static sound when the player is far from the TV static object."""
    global tv_static_is_playing
    if player.pos.x >= map_maker.danger_section_start_pos[0]:
        if not tv_static_is_playing:
            tv_static_sound.play(-1)
            tv_static_is_playing = True
            tv_static_sound.set_volume(0)
        max_distance = 350
        distance_to_tv = pygame.Vector2.distance_to(player.pos, map_maker.tv_static_pos)
        if distance_to_tv < max_distance:
            volume = (1 - (distance_to_tv / max_distance)) * tv_static_volume
            tv_static_sound.set_volume(volume)
    elif tv_static_is_playing:
        tv_static_is_playing = False
        tv_static_sound.stop()

def initialise_pathfinding(obstacle_group, path_sprites_group, show_path_sprites_group):
        pathfinding.CreateObstacleMap((200,200), 32, obstacle_group, path_sprites_group, 0, 0)
        path_find = pathfinding.Pathfinding((200, 200), show_path_sprites_group, path_sprites)
        return path_find
        
########## INITIALIZATIONS ##########
wall_list, floor_list, object_list, player_spawn_point, monster_spawn_point, player_interactable_objects = map_maker.create_map(map_maker.map_img)
player = bird(player_spawn_point)
player.interactable_objects = player_interactable_objects
camera = camera_script.camera(player, (screenW, screenH))

live_sprites = pygame.sprite.Group()
live_sprites.add(player)
all_sprites = pygame.sprite.Group()
floor_sprites = pygame.sprite.Group()
collision_list = pygame.sprite.Group()
path_sprites = pygame.sprite.Group()
show_path_sprites = pygame.sprite.Group()
top_layer = pygame.sprite.Group()

for wall_sprite in wall_list:
    all_sprites.add(wall_sprite)
    collision_list.add(wall_sprite)
for floor_sprite in floor_list:
    floor_sprites.add(floor_sprite)
for object_sprite in object_list:
    top_layer.add(object_sprite)
    if object_sprite.can_collide:
        collision_list.add(object_sprite)

player.define_collision_list(collision_list)
top_layer.add(player)
clock = pygame.time.Clock()
#path_finding = initialise_pathfinding(collision_list, path_sprites, show_path_sprites)
#path_finding.CreateLocalPathMap()
#entity = monster(monster_spawn_point, path_finding, player)
#live_sprites.add(entity)
########## MAIN LOOP ##########

def backrooms_game(screen):
    global run, dt, last_time, camera, live_sprites, all_sprites, light_hum_volume
    pygame.mixer.init()
    pygame.mixer.music.load("Sounds/light_hum.wav")
    pygame.mixer.music.set_volume(light_hum_volume)
    pygame.mixer.music.play(-1)
    while run:
        clock.tick(60)
        dt = time.time() - last_time
        last_time = time.time()
        screen.fill("black")
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
        camera.scroll()
        draw_sprites(floor_sprites, screen, camera.offset, camera.zoom_level)
        draw_sprites(all_sprites, screen, camera.offset, camera.zoom_level)
        draw_sprites(top_layer, screen, camera.offset, camera.zoom_level)
        update_sprites(live_sprites)
        reduce_lights_volume()
        reduce_tv_static_volume()
        player.interactable_objects_UI(camera)
        #print("sprites:", show_path_sprites)
        #draw_sprites(show_path_sprites, screen, camera.offset, camera.zoom_level)
        pygame.display.update()

backrooms_game(screen)

pygame.quit()