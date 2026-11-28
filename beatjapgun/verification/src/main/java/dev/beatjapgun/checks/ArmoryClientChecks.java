package dev.beatjapgun.checks;

import com.mojang.blaze3d.platform.InputConstants;
import com.mojang.blaze3d.platform.NativeImage;
import dev.beatjapgun.armory.*;
import dev.beatjapgun.armory.client.WorkshopScreen;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.List;
import java.util.EnumMap;
import java.util.UUID;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.renderer.item.MissingItemModel;
import net.minecraft.client.renderer.item.TrackingItemStackRenderState;
import net.minecraft.network.chat.Component;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.ComputeFovModifierEvent;
import net.neoforged.neoforge.common.NeoForge;

@EventBusSubscriber(modid = "beatjapgun_checks", value = Dist.CLIENT)
public final class ArmoryClientChecks {
    private enum Stage { TITLE, WORLD, OPEN, PREVIEW, BARE, SINGLE, FIT, BENCH_PICTURE, SCALED, TAKE, RETURN, LOAD, AIM, HOLD, HAND_PICTURE, SAVING }
    private static Stage stage = Stage.TITLE;
    private static Path report;
    private static final List<WeaponBody> PREVIEWS = List.of(WeaponBody.C96, WeaponBody.BAYI_CARBINE, WeaponBody.TYPE_38);
    private static int ticks, frames, preview, previousScale, testScale;
    private static byte[] fittedPixels, barePixels;
    private static int partPreview;
    private static final List<WorkshopModule> PARTS = List.of(WorkshopModule.BUDDY_PORTRAIT, WorkshopModule.EXTENDED_MAGAZINE,
            WorkshopModule.SCOPE, WorkshopModule.CALIBRATION_SCREW, WorkshopModule.QUICK_RELEASE);
    private static final int[] SOURCE = {3, 4, 1, 6, 5};
    private static final EnumMap<WorkshopModule, byte[]> singlePixels = new EnumMap<>(WorkshopModule.class);

    private static void openWorkshop(Minecraft client) {
        var id = client.player.getUUID();
        var server = client.getSingleplayerServer();
        stage = Stage.OPEN;
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            player.setGameMode(GameType.SURVIVAL);
            player.getInventory().setItem(0,new ItemStack(Armory.blank(WeaponBody.TYPE_100)));
            player.getInventory().setItem(1,new ItemStack(Armory.module(WorkshopModule.SCOPE)));
            player.getInventory().setItem(2,new ItemStack(Armory.AMMO.get(),4));
            player.getInventory().setItem(3,new ItemStack(Armory.module(WorkshopModule.BUDDY_PORTRAIT)));
            player.getInventory().setItem(4,new ItemStack(Armory.module(WorkshopModule.EXTENDED_MAGAZINE)));
            player.getInventory().setItem(5,new ItemStack(Armory.module(WorkshopModule.QUICK_RELEASE)));
            player.getInventory().setItem(6,new ItemStack(Armory.module(WorkshopModule.CALIBRATION_SCREW)));
            for (int i=0; i<PREVIEWS.size(); i++)
                player.getInventory().setItem(9+i,new ItemStack(Armory.blank(PREVIEWS.get(i))));
            var pos = player.blockPosition().offset(1,0,0);
            var level = player.level();
            level.setBlockAndUpdate(pos,Armory.WORKSHOP.get().defaultBlockState());
            player.openMenu(level.getBlockState(pos).getMenuProvider(level,pos));
        });
    }

    @SubscribeEvent public static void tick(ClientTickEvent.Post event) {
        var client=Minecraft.getInstance();
        if (!client.isGameLoadFinished()) return;
        // Recipe toasts from the fresh test world would cover the workshop title in its screenshots.
        if (client.player != null) client.gui.toastManager().clear();
        if (++ticks>2400) throw new AssertionError("Armory client timed out at " + stage);
        if (stage == Stage.SAVING) return;
        if (stage == Stage.TITLE && client.gui.overlay() == null) {
            stage = Stage.WORLD;
            report = Path.of(System.getProperty("beatjapgun.checkReport"));
            client.options.pauseOnLostFocus = false;
            var settings = new LevelSettings("workshop", GameType.SURVIVAL, LevelSettings.DifficultySettings.DEFAULT,
                    true, WorldDataConfiguration.DEFAULT);
            client.createWorldOpenFlows().createFreshLevel("workshop-" + UUID.randomUUID(), settings,
                    WorldOptions.testWorldWithRandomSeed(), WorldPresets::createTestWorldDimensions, client.gui.screen());
            return;
        }
        var player=client.player;
        if (player==null || client.gameMode==null) return;
        switch (stage) {
            case WORLD -> {
                if (client.gui.screen() == null && client.getSingleplayerServer() != null) openWorkshop(client);
            }
            case OPEN -> {
                if (!(client.gui.screen() instanceof WorkshopScreen) || ++frames<6) return;
                var menu = (WorkshopMenu)player.containerMenu;
                if (menu.body()!=null || menu.slots.subList(1,WorkshopMenu.INVENTORY_START).stream().anyMatch(s -> s.isActive()))
                    throw new AssertionError("Empty board must have no fitting slots");
                verifyModels(client);
                stage=Stage.SAVING;
                picture(client,"armory-workshop-empty.png",() -> {
                    move(client,WorkshopMenu.INVENTORY_START,0);
                    frames=0;
                    stage=Stage.PREVIEW;
                });
            }
            case PREVIEW -> {
                var menu=(WorkshopMenu)player.containerMenu;
                var body=PREVIEWS.get(preview);
                if (menu.body()!=body || ++frames<6) return;
                for (int i = 0; i < WorkshopMenu.MAX_SLOTS; i++)
                    if (menu.getSlot(WorkshopMenu.slotFor(i)).isActive() != (i < body.slotCount))
                        throw new AssertionError("Wrong socket shown for " + body);
                stage=Stage.SAVING;
                picture(client,"armory-workshop-"+body.id()+".png",() -> {
                    move(client,0,WorkshopMenu.INVENTORY_START+preview);
                    if (++preview < PREVIEWS.size()) {
                        move(client,WorkshopMenu.INVENTORY_START+preview,0);
                        frames=0;
                        stage=Stage.PREVIEW;
                    } else {
                        move(client,WorkshopMenu.HOTBAR_START,0);
                        frames=0;
                        stage=Stage.BARE;
                    }
                });
            }
            case BARE -> {
                var menu = (WorkshopMenu)player.containerMenu;
                if (menu.body()!=WeaponBody.TYPE_100 || ++frames<6) return;
                stage=Stage.SAVING;
                picture(client,"armory-workshop-type_100.png",() -> {
                    move(client,WorkshopMenu.HOTBAR_START+SOURCE[0],WorkshopMenu.slotFor(3));
                    frames=0;
                    stage=Stage.SINGLE;
                });
            }
            case SINGLE -> {
                var menu = (WorkshopMenu)player.containerMenu;
                var part = PARTS.get(partPreview);
                if (menu.fitting(3)!=part || ++frames<5) return;
                stage=Stage.SAVING;
                picture(client,"armory-fitting-"+part.getSerializedName()+".png",() -> {
                    move(client,WorkshopMenu.slotFor(3),WorkshopMenu.HOTBAR_START+SOURCE[partPreview]);
                    if (++partPreview==PARTS.size()) stage=Stage.FIT;
                    else {
                        move(client,WorkshopMenu.HOTBAR_START+SOURCE[partPreview],WorkshopMenu.slotFor(3));
                        stage=Stage.SINGLE;
                    }
                    frames=0;
                });
            }
            case FIT -> {
                var menu=(WorkshopMenu)player.containerMenu;
                if (menu.body()!=WeaponBody.TYPE_100) return;
                move(client,WorkshopMenu.HOTBAR_START+3,WorkshopMenu.slotFor(0));
                move(client,WorkshopMenu.HOTBAR_START+1,WorkshopMenu.slotFor(1));
                move(client,WorkshopMenu.HOTBAR_START+5,WorkshopMenu.slotFor(2));
                move(client,WorkshopMenu.HOTBAR_START+4,WorkshopMenu.slotFor(3));
                frames=0;
                stage=Stage.BENCH_PICTURE;
            }
            case BENCH_PICTURE -> {
                var menu=(WorkshopMenu)player.containerMenu;
                if (menu.fitting(1)!=WorkshopModule.SCOPE || menu.fittings().size()!=4 || ++frames<8) return;
                stage=Stage.SAVING;
                picture(client,"armory-workshop.png",() -> {
                    previousScale = client.options.guiScale().get();
                    testScale = client.getWindow().getGuiScale() == 2 ? 3 : 2;
                    client.options.guiScale().set(testScale);
                    frames = 0;
                    stage = Stage.SCALED;
                });
            }
            case SCALED -> {
                if (client.getWindow().getGuiScale()!=testScale || ++frames<6) return;
                stage = Stage.SAVING;
                picture(client,"armory-workshop-rescaled.png",() -> {
                    client.options.guiScale().set(previousScale);
                    press((WorkshopScreen)client.gui.screen(),Component.translatable("armory.beatjapgun.assemble"));
                    stage=Stage.TAKE;
                });
            }
            case TAKE -> {
                var menu=(WorkshopMenu)player.containerMenu;
                var result=menu.getCarried();
                if (!result.is(Armory.gun(WeaponBody.TYPE_100))) return;
                if (menu.body()!=null || GunLoadout.of(result).installed(1)!=WorkshopModule.SCOPE || GunLoadout.of(result).fittings().size()!=4)
                    throw new AssertionError("Server result must contain the chosen fittings and consume the blank");
                client.gameMode.handleContainerInput(menu.containerId,WorkshopMenu.HOTBAR_START,0,ContainerInput.PICKUP,player);
                player.closeContainer();
                stage=Stage.RETURN;
            }
            case RETURN -> {
                if (!(player.getMainHandItem().is(Armory.gun(WeaponBody.TYPE_100)))) return;
                var reload = KeyMapping.get("key.beatjap.reload");
                if (reload == null || reload.getDefaultKey().getValue() != InputConstants.KEY_R)
                    throw new AssertionError("Default reload binding");
                KeyMapping.click(reload.getKey());
                stage=Stage.LOAD;
            }
            case LOAD -> {
                if (GunLoadout.of(player.getMainHandItem()).rounds()!=4) return;
                if (Math.abs(NeoForge.EVENT_BUS.post(new ComputeFovModifierEvent(player,1,1)).getNewFovModifier()-1)>.001F)
                    throw new AssertionError("Unraised gun zoomed");
                player.setXRot(3);
                client.options.keyUse.setDown(true);
                client.gameMode.useItem(player,InteractionHand.MAIN_HAND);
                frames=0;
                stage=Stage.AIM;
            }
            case AIM -> {
                if (!player.isUsingItem() || ++frames<12) return;
                var fov = NeoForge.EVENT_BUS.post(new ComputeFovModifierEvent(player,1,1));
                if (GunLoadout.of(player.getMainHandItem()).rounds()!=4 || Math.abs(fov.getNewFovModifier()-.55F)>.001F)
                    throw new AssertionError("Right click must aim and retain rounds");
                stage=Stage.SAVING;
                picture(client,"armory-scope.png",() -> {
                    var server = client.getSingleplayerServer();
                    var id = player.getUUID();
                    server.execute(() -> server.getPlayerList().getPlayer(id).getInventory().add(new ItemStack(Armory.AMMO.get(),2)));
                    client.options.keyAttack.setDown(true);
                    stage=Stage.HOLD;
                });
            }
            case HOLD -> {
                if (GunLoadout.of(player.getMainHandItem()).rounds()!=0 || player.getMainHandItem().getDamageValue()!=6) return;
                client.options.keyAttack.setDown(false);
                client.options.keyUse.setDown(false);
                player.setXRot(0);
                if (player.getInventory().countItem(Armory.AMMO.get())!=0) throw new AssertionError("Unsynced reserves");
                frames=0;
                stage=Stage.HAND_PICTURE;
            }
            case HAND_PICTURE -> {
                if (++frames<8) return;
                stage=Stage.SAVING;
                picture(client,"armory-first-person.png",() -> {
                    try {
                        Files.writeString(report,"PASS: blank-driven workshop, four vector profiles, five individual removable decals and combined overlay at two GUI scales, four universal slot layouts, four baked gun models, date-free tooltips, reload binding, right-click scope view and held attack across an empty magazine and automatic reload.\n");
                    } catch (Exception e) { throw new IllegalStateException(e); }
                    client.stop();
                });
            }
            default -> {}
        }
    }

    private static Button find(WorkshopScreen screen, Component label) {
        for (var child:screen.children()) if (child instanceof Button b && b.visible &&
                b.getMessage().getString().strip().equals(label.getString())) return b;
        return null;
    }
    private static void move(Minecraft client,int from,int to) {
        var player = client.player;
        int id = player.containerMenu.containerId;
        client.gameMode.handleContainerInput(id,from,0,ContainerInput.PICKUP,player);
        client.gameMode.handleContainerInput(id,to,0,ContainerInput.PICKUP,player);
    }
    private static void press(WorkshopScreen screen,Component label) {
        var button=find(screen,label);
        if (button==null || !button.active) throw new AssertionError("Disabled or absent button "+label);
        button.onPress(new KeyEvent(InputConstants.KEY_SPACE,0,0));
    }
    private static void verifyModels(Minecraft client) {
        for (var body:WeaponBody.values()) {
            var id=Armory.id(body.id());
            var gun = new ItemStack(Armory.gun(body));
            var lines = gun.getTooltipLines(Item.TooltipContext.of(client.level),client.player,TooltipFlag.NORMAL)
                    .stream().map(Component::getString).toList();
            if (!lines.contains(Component.translatable("faction.beatjapgun."+body.faction).getString()) ||
                    lines.stream().anyMatch(line -> line.contains(Integer.toString(body.year))))
                throw new AssertionError("Tooltip faction or unwanted date on " + body);
            var drawing = Armory.id("workshop/"+body.id()+".svg");
            if (client.getResourceManager().getResource(drawing).isEmpty()) throw new AssertionError("Missing vector " + drawing);
            if (client.getModelManager().getItemModel(id) instanceof MissingItemModel) throw new AssertionError("Missing "+id);
            for (var context:List.of(ItemDisplayContext.GUI,ItemDisplayContext.FIRST_PERSON_RIGHT_HAND,ItemDisplayContext.THIRD_PERSON_RIGHT_HAND)) {
                var state=new TrackingItemStackRenderState();
                client.getItemModelResolver().updateForLiving(state,new ItemStack(Armory.gun(body)),context,client.player);
                var material=state.pickParticleMaterial(RandomSource.create(0));
                if (state.getModelBoundingBox().getSize()<=0 || material==null ||
                        !material.sprite().contents().name().equals(Armory.id("item/armory_materials")))
                    throw new AssertionError("Missing geometry or texture for "+body+" in "+context);
            }
        }
    }
    private static void picture(Minecraft client,String name,Runnable next) {
        var screen = client.gui.screen() instanceof WorkshopScreen w && w.getMenu().body()!=null ? w : null;
        int scale = client.getWindow().getGuiScale();
        int left = screen == null ? 0 : (screen.getLeftPos()+81)*scale;
        int top = screen == null ? 0 : (screen.getTopPos()+47)*scale;
        Screenshot.takeScreenshot(client.gameRenderer.mainRenderTarget(), image -> {
            try(image) {
                if (screen != null) verifyDrawing(image, left, top, scale, name);
                image.writeToFile(report.resolveSibling(name));
            }
            catch(Exception e) { throw new IllegalStateException(e); }
            client.execute(next);
        });
    }

    private static void verifyDrawing(NativeImage pixels, int left, int top, int scale, String name) {
        int[] counts = new int[12];
        byte[] drawing = new byte[192*58];
        for (int y = 0; y < 58; y++) {
            for (int x = 0; x < 192; x++) {
                int sx = left+x*scale, sy = top+y*scale;
                int color = pixels.getPixel(sx,sy);
                int ink = switch (color & 0xffffff) {
                    case 0x72d0d3 -> 1;
                    case 0xe7f5f2 -> 2;
                    case 0xe37275 -> 3;
                    case 0xebcb81 -> 4;
                    case 0x83cb93 -> 5;
                    case 0xfc4f52 -> 6;
                    case 0x65e85e -> 7;
                    case 0xffdd55 -> 8;
                    case 0x3e91bb -> 9;
                    case 0xfff5d9 -> 10;
                    case 0x263d50 -> 11;
                    default -> 0;
                };
                if (ink == 0) continue;
                drawing[y*192+x] = (byte)ink;
                counts[ink]++;
                for (int dy=0; dy<scale; dy++) for (int dx=0; dx<scale; dx++) {
                    if (pixels.getPixel(sx+dx,sy+dy) != color)
                        throw new AssertionError("Partial Minecraft GUI pixel in " + name);
                }
            }
        }
        int highlights = counts[3]+counts[4]+counts[5];
        if (counts[1]<100 || counts[2]<100 || counts[3]<4 || counts[4]<4 || counts[5]<4 ||
                highlights*3>counts[1]+counts[2] || counts[1]+counts[2]+highlights>drawing.length/8)
            throw new AssertionError("Expected an open outline with all five inks in " + name);
        int accents = counts[6] + counts[7] + counts[8];
        if (name.equals("armory-workshop-type_100.png")) {
            if (accents != 0) throw new AssertionError("Bare drawing already has fitting ink");
            barePixels = drawing;
        }
        if (name.startsWith("armory-fitting-")) {
            var part = PARTS.get(partPreview);
            if (counts[6]<2 || counts[7]<2 || counts[8]<2 || accents<25)
                throw new AssertionError("Missing colored decal for " + part);
            for (var seen : singlePixels.values()) if (Arrays.equals(seen,drawing))
                throw new AssertionError("Two fittings have the same visible decal");
            singlePixels.put(part, drawing);
        }
        if (name.equals("armory-workshop.png")) {
            var expected = barePixels.clone();
            for (var p : List.of(WorkshopModule.BUDDY_PORTRAIT, WorkshopModule.SCOPE, WorkshopModule.QUICK_RELEASE, WorkshopModule.EXTENDED_MAGAZINE)) {
                var single = singlePixels.get(p);
                for (int i=0;i<expected.length;i++) if (single[i]!=barePixels[i]) expected[i]=single[i];
            }
            if (!Arrays.equals(expected,drawing)) throw new AssertionError("Installed decals must follow their parts across slots");
            fittedPixels = drawing;
        }
        if (name.equals("armory-workshop-rescaled.png") && !Arrays.equals(fittedPixels,drawing))
            throw new AssertionError("Changing GUI scale changed the gun's logical pixels");
    }
}
