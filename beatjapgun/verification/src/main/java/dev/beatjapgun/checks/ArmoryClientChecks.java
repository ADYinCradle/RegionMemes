package dev.beatjapgun.checks;

import com.mojang.blaze3d.platform.InputConstants;
import com.mojang.blaze3d.platform.Lighting;
import com.mojang.blaze3d.vertex.PoseStack;
import dev.beatjapgun.armory.*;
import dev.beatjapgun.armory.client.WorkshopScreen;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.UUID;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.navigation.ScreenRectangle;
import net.minecraft.client.gui.render.pip.PictureInPictureRenderer;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.item.MissingItemModel;
import net.minecraft.client.renderer.item.TrackingItemStackRenderState;
import net.minecraft.client.renderer.state.gui.pip.PictureInPictureRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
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
import net.neoforged.neoforge.client.event.RegisterPictureInPictureRenderersEvent;
import net.neoforged.neoforge.common.NeoForge;

@EventBusSubscriber(modid = "beatjapgun_checks", value = Dist.CLIENT)
public final class ArmoryClientChecks {
    private enum Stage { TITLE, WORLD, OPEN, PREVIEW, FIT, BENCH_PICTURE, TAKE, RETURN, LOAD, HOLD, HAND_PICTURE, GALLERY, SAVING }
    private static Stage stage = Stage.TITLE;
    private static Path report;
    private static final List<WeaponBody> PREVIEWS = List.of(WeaponBody.C96, WeaponBody.BAYI_CARBINE, WeaponBody.TYPE_38);
    private static int ticks, frames, preview;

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
            player.getInventory().setItem(3,new ItemStack(Armory.module(WorkshopModule.EMBER_RUNE)));
            player.getInventory().setItem(4,new ItemStack(Armory.module(WorkshopModule.EXTENDED_MAGAZINE)));
            player.getInventory().setItem(5,new ItemStack(Armory.module(WorkshopModule.ECHO_SEAL)));
            player.getInventory().setItem(6,new ItemStack(Armory.module(WorkshopModule.VENOM_RUNE)));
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
        if (client.gui.screen() instanceof WorkshopScreen) client.gui.toastManager().clear();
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
                for (var socket : WorkshopModule.Socket.values())
                    if (menu.getSlot(WorkshopMenu.slotFor(socket)).isActive()!=body.sockets.contains(socket))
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
                        stage=Stage.FIT;
                    }
                });
            }
            case FIT -> {
                var menu=(WorkshopMenu)player.containerMenu;
                if (menu.body()!=WeaponBody.TYPE_100) return;
                move(client,WorkshopMenu.HOTBAR_START+1,WorkshopMenu.slotFor(WorkshopModule.Socket.OPTIC));
                move(client,WorkshopMenu.HOTBAR_START+3,WorkshopMenu.slotFor(WorkshopModule.Socket.AMMUNITION));
                frames=0;
                stage=Stage.BENCH_PICTURE;
            }
            case BENCH_PICTURE -> {
                var menu=(WorkshopMenu)player.containerMenu;
                if (menu.fitting(WorkshopModule.Socket.OPTIC)!=WorkshopModule.SCOPE ||
                        menu.fitting(WorkshopModule.Socket.AMMUNITION)!=WorkshopModule.EMBER_RUNE || ++frames<8) return;
                stage=Stage.SAVING;
                picture(client,"armory-workshop.png",() -> {
                    press((WorkshopScreen)client.gui.screen(),Component.translatable("armory.beatjapgun.assemble"));
                    stage=Stage.TAKE;
                });
            }
            case TAKE -> {
                var menu=(WorkshopMenu)player.containerMenu;
                var result=menu.getCarried();
                if (!result.is(Armory.gun(WeaponBody.TYPE_100))) return;
                if (menu.body()!=null || !GunLoadout.of(result).modules().containsAll(List.of(WorkshopModule.SCOPE,WorkshopModule.EMBER_RUNE)))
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
                client.options.keyShift.setDown(true);
                stage=Stage.LOAD;
            }
            case LOAD -> {
                if (GunLoadout.of(player.getMainHandItem()).rounds()!=4) return;
                var fov = NeoForge.EVENT_BUS.post(new ComputeFovModifierEvent(player, 1, 1));
                if (!player.isShiftKeyDown() || Math.abs(fov.getNewFovModifier() - .55F) > .001F)
                    throw new AssertionError("Fitted scope must zoom when crouched");
                client.options.keyShift.setDown(false);
                player.setXRot(-70);
                client.options.keyUse.setDown(true);
                client.gameMode.useItem(player,InteractionHand.MAIN_HAND);
                stage=Stage.HOLD;
            }
            case HOLD -> {
                if (GunLoadout.of(player.getMainHandItem()).rounds()!=0 || player.getMainHandItem().getDamageValue()!=4) return;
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
                    client.gui.setScreen(new CatalogPicture());
                    frames=0;
                    stage=Stage.GALLERY;
                });
            }
            case GALLERY -> {
                if (++frames<12) return;
                stage=Stage.SAVING;
                picture(client,"armory-catalog.png",() -> {
                    try {
                        Files.writeString(report,"PASS: blank-driven workshop, all four socket layouts, four baked gun models, physical fitting slots, tooltip dates removed, scope zoom, reload key and sustained fire.\n");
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
            for (String optic : body.sockets.contains(WorkshopModule.Socket.OPTIC) ? List.of("", "_optic") : List.of(""))
                for (String ext : body.sockets.contains(WorkshopModule.Socket.MAGAZINE) ? List.of("", "_extension") : List.of("")) {
                    var texture = Armory.id("textures/gui/workshop/"+body.id()+optic+ext+".png");
                    if (client.getResourceManager().getResource(texture).isEmpty()) throw new AssertionError("Missing drawing " + texture);
                }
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
        Screenshot.takeScreenshot(client.gameRenderer.mainRenderTarget(), image -> {
            try(image) { image.writeToFile(report.resolveSibling(name)); }
            catch(Exception e) { throw new IllegalStateException(e); }
            client.execute(next);
        });
    }

    // Render each actual baked model at the size of its card, bypassing the small inventory icon cache.
    private record ModelPreview(TrackingItemStackRenderState item, int x0, int y0, int x1, int y1,
                                float scale) implements PictureInPictureRenderState {
        @Override public ScreenRectangle scissorArea() { return null; }
        @Override public ScreenRectangle bounds() { return PictureInPictureRenderState.getBounds(x0, y0, x1, y1, null); }
    }

    @SubscribeEvent
    public static void registerPreviews(RegisterPictureInPictureRenderersEvent event) {
        event.register(ModelPreview.class, ModelPreviewRenderer::new);
    }

    private static final class ModelPreviewRenderer extends PictureInPictureRenderer<ModelPreview> {
        @Override public Class<ModelPreview> getRenderStateClass() { return ModelPreview.class; }
        @Override protected float getTranslateY(int height, int guiScale) { return height / 2.0F; }
        @Override protected String getTextureLabel() { return "armory_catalog_model"; }
        @Override protected void renderToTexture(ModelPreview preview, PoseStack pose, SubmitNodeCollector nodes) {
            Minecraft.getInstance().gameRenderer.lighting().setupFor(Lighting.Entry.ITEMS_3D);
            pose.scale(1, -1, -1);
            var center = preview.item().getModelBoundingBox().getCenter();
            pose.translate(-center.x, -center.y, 0);
            preview.item().submit(pose, nodes, 15728880, OverlayTexture.NO_OVERLAY, 0);
        }
    }

    private static final class CatalogPicture extends Screen {
        CatalogPicture() { super(Component.literal("枪型一览")); }
        @Override public boolean isPauseScreen() { return false; }
        @Override public void extractRenderState(GuiGraphicsExtractor g,int mx,int my,float partial) {
            int page=Math.min(width-16,530), left=(width-page)/2;
            int header=29, gap=5, w=(page-gap)/2, h=(height-header-12-gap)/2;
            g.fill(0,0,width,height,0xff202927);
            g.text(font,"加工工坊  /  枪型一览",left+1,10,0xfff3e9cf,false);
            String version="BEATJAPGUN  0.4.0";
            g.text(font,version,left+page-font.width(version)-2,10,0xffb5c3af,false);
            card(g,left,header,w,h,WeaponBody.C96,"中国","毛瑟 C96","2 槽");
            card(g,left+w+gap,header,w,h,WeaponBody.TYPE_38,"日本","三八式步枪","1 槽");
            card(g,left,header+h+gap,w,h,WeaponBody.BAYI_CARBINE,"中国","八一式马步枪","3 槽");
            card(g,left+w+gap,header+h+gap,w,h,WeaponBody.TYPE_100,"日本","百式冲锋枪","4 槽");
        }
        private void card(GuiGraphicsExtractor g,int x,int y,int w,int h,WeaponBody body,String origin,String name,String slots) {
            g.fill(x,y,x+w,y+h,0xffdbd6c5);
            g.fill(x,y,x+w,y+2,body.faction.equals("china") ? 0xff708d76 : 0xffa27459);
            g.text(font,origin,x+7,y+7,0xff48574d,false);
            g.text(font,name,x+7,y+h-14,0xff29332e,false);
            g.text(font,slots,x+w-font.width(slots)-7,y+h-14,0xff576357,false);
            var item = new TrackingItemStackRenderState();
            minecraft.getItemModelResolver().updateForLiving(item, new ItemStack(Armory.gun(body)),
                    ItemDisplayContext.GUI, minecraft.player);
            var bounds = item.getModelBoundingBox();
            float scale = (float) Math.min((w - 24) / bounds.getXsize(), (h - 37) / bounds.getYsize());
            if (body == WeaponBody.BAYI_CARBINE || body == WeaponBody.TYPE_100) scale *= .89F;
            g.submitPictureInPictureRenderState(new ModelPreview(item, x + 4, y + 16, x + w - 4, y + h - 15, scale));
        }
    }
}
