package dev.tides;

import dev.tides.client.TidesClient;
import dev.tides.client.TideMusic;
import dev.tides.client.WhaleRenderer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RenderFrameEvent;
import net.neoforged.neoforge.client.event.sound.PlayStreamingSourceEvent;

@EventBusSubscriber(modid = Tides.MOD_ID, value = Dist.CLIENT)
public final class ClientChecks {
    private static final String DIR = System.getProperty("tides.check");
    private static CompletableFuture<Void> pending = CompletableFuture.completedFuture(null);
    private static int step, ticks, stable, frames;
    private static double before;
    private static volatile long firstNote;
    private static volatile int starts;

    @SubscribeEvent
    public static void track(PlayStreamingSourceEvent event) {
        var sound = event.getSound().getIdentifier();
        if (DIR != null && sound.getNamespace().equals(Tides.MOD_ID) && sound.getPath().startsWith("music.")) {
            if (starts++ == 0) firstNote = System.nanoTime();
        }
    }

    private static void checkMusic(int phase) {
        if (TideMusic.playingPhase() != phase || TideMusic.activeStreams() != (phase == 0 ? 0 : 1))
            throw new AssertionError("Expected movement " + phase + ", heard " + TideMusic.playingPhase()
                    + ", channels " + TideMusic.activeStreams());
    }

    @SubscribeEvent
    public static void render(RenderFrameEvent.Post event) { frames++; }

    private static void next() {
        System.out.println("Tides client checkpoint " + step);
        step++;
        stable = frames = 0;
    }

    @SubscribeEvent
    public static void tick(ClientTickEvent.Post event) throws Exception {
        if (DIR == null || step == 21) return;
        if (++ticks > 2400) throw new AssertionError("Tides client stuck on " + step);
        var mc = Minecraft.getInstance();
        if (!mc.isGameLoadFinished() || !pending.isDone() || mc.gui.overlay() != null) return;
        pending.join();
        if (step == 0) {
            Files.createDirectories(Path.of(DIR));
            mc.options.pauseOnLostFocus = false;
            mc.options.tutorialStep = net.minecraft.client.tutorial.TutorialSteps.NONE;
            mc.options.fov().set(51);
            mc.options.setCameraType(CameraType.FIRST_PERSON);
            String name = "tides-" + UUID.randomUUID();
            var settings = new LevelSettings(name, GameType.CREATIVE, LevelSettings.DifficultySettings.DEFAULT,
                    true, WorldDataConfiguration.DEFAULT);
            next();
            mc.createWorldOpenFlows().createFreshLevel(name, settings, WorldOptions.testWorldWithRandomSeed(),
                    WorldPresets::createTestWorldDimensions, mc.gui.screen());
            return;
        }
        var player = mc.player;
        if (player == null || mc.level == null || mc.gui.screen() != null) return;
        var server = mc.getSingleplayerServer();
        var id = player.getUUID();
        if (step == 1) {
            pending = server.submit(() -> {
                var p = server.getPlayerList().getPlayer(id);
                p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Tides.SEAL.get()));
                Tides.SEAL.get().use(p.level(), p, InteractionHand.MAIN_HAND);
                if (p.level().dimension() != Arena.DIMENSION) throw new AssertionError("Seal did not enter");
            });
            next();
            return;
        }
        if (step == 20) {
            if (mc.level.dimension() != Level.OVERWORLD || ++stable < 28) return;
            if (TidesClient.target() != null) throw new AssertionError("Lock survived travel");
            checkMusic(0);
            next();
            mc.disconnectFromWorld(Component.literal("Tides client checks complete"));
            checkMusic(0);
            Files.writeString(Path.of(DIR, "check.txt"), "PASS seal, arena, three forms, single-stream score, loop, phase changes, victory fade out, rematch music, shoulder lock, sword, roll, live sweep, return and re-entry");
            mc.stop();
            return;
        }
        if (mc.level.dimension() != Arena.DIMENSION) return;
        var bosses = mc.level.getEntitiesOfClass(WhaleEmpress.class, player.getBoundingBox().inflate(50), WhaleEmpress::isAlive);
        if (step == 17) {
            if (!bosses.isEmpty() || ++stable < 30) return;
            checkMusic(0);
            pending = server.submit(() -> {
                var p = server.getPlayerList().getPlayer(id);
                if (!Arena.leave(p) || !Arena.enter(p)) throw new AssertionError("Rematch failed");
                // The unarmoured test player has already taken a live sweep. Hold the
                // rematch still while the client waits for the new music source.
                p.level().getEntities(Tides.BOSS.get(), WhaleEmpress::isAlive).getFirst().setNoAi(true);
            });
            next();
            return;
        }
        if (bosses.isEmpty()) return;
        var boss = bosses.getFirst();
        if (bosses.size() != 1 || !(mc.getEntityRenderDispatcher().getRenderer(boss) instanceof WhaleRenderer))
            throw new AssertionError("Expected one rendered boss");
        switch (step) {
            case 2, 4, 6 -> {
                if (!mc.gui.hud.isHidden()) mc.gui.hud.toggle();
                int phase = step / 2;
                pending = server.submit(() -> {
                    var p = server.getPlayerList().getPlayer(id);
                    var b = p.level().getEntities(Tides.BOSS.get(), WhaleEmpress::isAlive).getFirst();
                    b.snapTo(8.5, 81, 8.5, 0, 0);
                    b.setNoAi(true);
                    b.practice(phase);
                    p.teleportTo(p.level(), 13.5, 81, 25.5, Set.of(), 163.61F, phase == 1 ? -5 : -11, true);
                });
                next();
            }
            case 3, 5, 7 -> {
                if (boss.phase() != step / 2 || !mc.levelRenderer.isSectionCompiledAndVisible(boss.blockPosition(), 500L)) return;
                player.setYRot(163.61f);
                player.setXRot(boss.phase() == 1 ? -5 : -11);
                if (++stable < 38 || frames < 12) return;
                checkMusic(boss.phase());
                if (starts != 1) throw new AssertionError("Score restarted during duel");
                // Pass the 48 s wrap point with the original OpenAL source still playing.
                if (step == 7 && System.nanoTime() - firstNote < 50_000_000_000L) return;
                pending = capture(mc, "phase" + boss.phase());
                next();
            }
            case 8 -> {
                if (mc.gui.hud.isHidden()) mc.gui.hud.toggle();
                mc.gui.hud.getChat().clearMessages(false);
                mc.options.fov().set(76);
                mc.options.setCameraType(CameraType.THIRD_PERSON_BACK);
                pending = server.submit(() -> {
                    var p = server.getPlayerList().getPlayer(id);
                    var b = p.level().getEntities(Tides.BOSS.get(), WhaleEmpress::isAlive).getFirst();
                    b.practice(0);
                    p.setGameMode(GameType.SURVIVAL);
                    p.setInvulnerableTime(0);
                    p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.DIAMOND_SWORD));
                    p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(Items.SHIELD));
                    p.teleportTo(p.level(), 8.5, 81, 13.15, Set.of(), 180, -7, true);
                });
                next();
            }
            case 9 -> {
                if (!Combat.isSword(player) || boss.phase() != 1 || player.distanceTo(boss) > 5 || ++stable < 22) return;
                if (stable == 22) TidesClient.toggleLock();
                if (stable < 35) return;
                checkMusic(1);
                if (TidesClient.target() != boss) throw new AssertionError("Lock failed");
                before = boss.getHealth();
                CombatNet.send(Input.LIGHT);
                next();
            }
            case 10 -> {
                var state = Combat.state(player);
                if (state.action() != Action.LIGHT1 || state.age(player) < 4) return;
                Vec3 side = Vec3.directionFromRotation(0, player.getYRot() + 90);
                Vec3 boom = mc.gameRenderer.mainCamera().position().subtract(player.position());
                if (Math.abs(boom.dot(side)) < .5) throw new AssertionError("Missing shoulder offset");
                pending = capture(mc, "duel");
                next();
            }
            case 11 -> {
                if (boss.getHealth() >= before || Combat.state(player).action() != Action.IDLE) return;
                before = player.distanceTo(boss);
                CombatNet.send(Input.DODGE);
                next();
            }
            case 12 -> {
                var state = Combat.state(player);
                if (state.action() != Action.DODGE || state.age(player) < 4) return;
                pending = capture(mc, "roll");
                next();
            }
            case 13 -> {
                if (Combat.state(player).action() != Action.IDLE) return;
                if (player.distanceTo(boss) < before + .7) throw new AssertionError("Backstep failed");
                pending = server.submit(() -> {
                    var p = server.getPlayerList().getPlayer(id);
                    var b = p.level().getEntities(Tides.BOSS.get(), WhaleEmpress::isAlive).getFirst();
                    p.teleportTo(p.level(), 8.5, 81, 13.5, Set.of(), 180, -7, true);
                    b.setNoAi(false);
                    b.setTarget(p);
                    b.begin(Move.SWEEP);
                });
                next();
            }
            case 14 -> {
                if (boss.move() != Move.SWEEP || boss.moveAge() < Move.SWEEP.hit - 2) return;
                pending = capture(mc, "sweep");
                next();
            }
            case 15 -> {
                if (player.getHealth() >= 20) return;
                pending = server.submit(() -> {
                    var p = server.getPlayerList().getPlayer(id);
                    if (!Arena.leave(p) || !Arena.enter(p)) throw new AssertionError("Re-entry failed");
                    var live = p.level().getEntities(Tides.BOSS.get(), WhaleEmpress::isAlive);
                    if (live.size() != 1 || live.getFirst().getHealth() != live.getFirst().getMaxHealth())
                        throw new AssertionError("Missing, duplicated or injured boss");
                    live.getFirst().setNoAi(true);
                });
                next();
            }
            case 16 -> {
                if (player.distanceTo(boss) < 15 || ++stable < 42) return;
                checkMusic(1);
                pending = server.submit(() -> {
                    var p = server.getPlayerList().getPlayer(id);
                    var b = p.level().getEntities(Tides.BOSS.get(), WhaleEmpress::isAlive).getFirst();
                    b.hurtServer(p.level(), p.damageSources().playerAttack(p), 1500);
                    if (b.isAlive()) throw new AssertionError("Expected victory");
                });
                next();
            }
            case 18 -> {
                if (++stable < 42) return;
                checkMusic(1);
                pending = server.submit(() -> {
                    var p = server.getPlayerList().getPlayer(id);
                    if (p.level().getEntities(Tides.BOSS.get(), WhaleEmpress::isAlive).size() != 1)
                        throw new AssertionError("Expected one new boss");
                });
                next();
            }
            case 19 -> {
                player.connection.sendCommand("tides return");
                next();
            }
            default -> throw new AssertionError(step);
        }
    }

    private static CompletableFuture<Void> capture(Minecraft mc, String file) {
        var done = new CompletableFuture<Void>();
        Screenshot.takeScreenshot(mc.gameRenderer.mainRenderTarget(), image -> {
            try (image) {
                image.writeToFile(Path.of(DIR, file + ".png"));
                done.complete(null);
            } catch (Throwable problem) { done.completeExceptionally(problem); }
        });
        return done;
    }
}
