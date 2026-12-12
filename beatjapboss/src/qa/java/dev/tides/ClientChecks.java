package dev.tides;

import dev.tides.client.DeepseekNpcRenderer;
import dev.tides.client.TideMusic;
import dev.tides.client.WhaleRenderer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import net.minecraft.client.CameraType;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.EntityHitResult;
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
    private static int rangedStage;
    private static double before;
    private static Vec3 defeat;
    private static volatile long firstNote;
    private static volatile int starts;

    @SubscribeEvent
    public static void track(PlayStreamingSourceEvent event) {
        var sound = event.getSound().getIdentifier();
        if (DIR != null && sound.getNamespace().equals(Tides.NAMESPACE) && sound.getPath().startsWith("music.")) {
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
        if (DIR == null || step == 23) return;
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
        if (step == 22) {
            if (mc.level.dimension() != Level.OVERWORLD || ++stable < 28) return;
            checkMusic(0);
            next();
            mc.disconnectFromWorld(Component.literal("Tides client checks complete"));
            checkMusic(0);
            Files.writeString(Path.of(DIR, "check.txt"), "PASS seal, arena, three forms, single-stream score, loop, phase changes, victory fade out, rematch music, vanilla sword click, roll, armoured sweep, invulnerable victory NPC, rematch cleanup, return and re-entry");
            mc.stop();
            return;
        }
        if (mc.level.dimension() != Arena.DIMENSION) return;
        var bosses = mc.level.getEntitiesOfClass(WhaleEmpress.class, player.getBoundingBox().inflate(50), WhaleEmpress::isAlive);
        if (step == 17) {
            if (!bosses.isEmpty() || ++stable < 30) return;
            var visitors = mc.level.getEntitiesOfClass(DeepseekNpc.class, player.getBoundingBox().inflate(64), DeepseekNpc::isAlive);
            if (visitors.isEmpty() && stable < 80) return;
            if (visitors.size() != 1 || visitors.getFirst().distanceToSqr(defeat) > 16)
                throw new AssertionError("Expected one visitor near the defeated boss");
            checkMusic(0);
            if (!mc.gui.hud.isHidden()) mc.gui.hud.toggle();
            mc.options.setCameraType(CameraType.FIRST_PERSON);
            mc.options.fov().set(46);
            pending = server.submit(() -> {
                var p = server.getPlayerList().getPlayer(id);
                var live = p.level().getEntities(Tides.NPC.get(), DeepseekNpc::isAlive);
                if (live.size() != 1) throw new AssertionError("Duplicate or missing victory NPC");
                var npc = live.getFirst();
                float hp = npc.getHealth();
                if (npc.hurtServer(p.level(), p.damageSources().playerAttack(p), 1500)
                        || !npc.isAlive() || npc.getHealth() != hp)
                    throw new AssertionError("Player attack injured victory NPC");
                p.teleportTo(p.level(), npc.getX(), npc.getY(), npc.getZ() + 4, Set.of(), 180, 10, true);
            });
            next();
            return;
        }
        if (step == 18) {
            var visitors = mc.level.getEntitiesOfClass(DeepseekNpc.class, player.getBoundingBox().inflate(6), DeepseekNpc::isAlive);
            if (visitors.isEmpty()) return;
            var npc = visitors.getFirst();
            if (!(mc.getEntityRenderDispatcher().getRenderer(npc) instanceof DeepseekNpcRenderer))
                throw new AssertionError("Missing victory NPC renderer");
            player.setYRot(180);
            player.setXRot((float) Math.toDegrees(Math.atan2(player.getEyeY() - npc.getY(.52), 4)));
            if (++stable < 30 || frames < 12 || !mc.levelRenderer.isSectionCompiledAndVisible(npc.blockPosition(), 500L)) return;
            pending = capture(mc, "victory");
            next();
            return;
        }
        if (step == 19) {
            checkMusic(0);
            if (mc.gui.hud.isHidden()) mc.gui.hud.toggle();
            mc.options.fov().set(76);
            pending = server.submit(() -> {
                var p = server.getPlayerList().getPlayer(id);
                if (!Arena.leave(p) || !Arena.enter(p)) throw new AssertionError("Rematch failed");
                // Hold the rematch still while the client waits for the new music source.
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
                if (step == 7 && rangedStage < 7) {
                    checkRanged(mc, boss);
                    return;
                }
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
                    armour(p);
                    p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.DIAMOND_SWORD));
                    p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(Items.SHIELD));
                    p.teleportTo(p.level(), 8.5, 81, 12.75, Set.of(), 180, 0, true);
                });
                next();
            }
            case 9 -> {
                if (!player.getMainHandItem().is(Items.DIAMOND_SWORD) || boss.phase() != 1 || player.distanceTo(boss) > 5) return;
                player.setYRot(180);
                player.setXRot(0);
                if (++stable < 35 || !(mc.hitResult instanceof EntityHitResult hit) || hit.getEntity() != boss) return;
                checkMusic(1);
                before = boss.getHealth();
                KeyMapping.click(mc.options.keyAttack.getKey());
                next();
            }
            case 10 -> {
                if (++stable < 3) return;
                if (Combat.state(player).action() != Action.IDLE || player.getAttackStrengthScale(0) >= 1)
                    throw new AssertionError("Expected vanilla sword cooldown");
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
                var resistance = player.getEffect(MobEffects.RESISTANCE);
                if (player.getArmorValue() != 20 || resistance == null || resistance.getAmplifier() != 0
                        || !resistance.isInfiniteDuration())
                    throw new AssertionError("Missing full diamond armour or Resistance I");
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
                // 26 raw damage, 20 armour, 8 toughness, Resistance I.
                if (Math.abs(player.getHealth() - 10.432F) > .05F)
                    throw new AssertionError("Unexpected protected sweep health " + player.getHealth());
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
                defeat = boss.position();
                pending = server.submit(() -> {
                    var p = server.getPlayerList().getPlayer(id);
                    var b = p.level().getEntities(Tides.BOSS.get(), WhaleEmpress::isAlive).getFirst();
                    b.hurtServer(p.level(), p.damageSources().playerAttack(p), 1500);
                    if (b.isAlive()) throw new AssertionError("Expected victory");
                });
                next();
            }
            case 20 -> {
                if (++stable < 42) return;
                checkMusic(1);
                if (!mc.level.getEntitiesOfClass(DeepseekNpc.class, player.getBoundingBox().inflate(64)).isEmpty())
                    throw new AssertionError("Victory NPC visible during rematch");
                pending = server.submit(() -> {
                    var p = server.getPlayerList().getPlayer(id);
                    if (p.level().getEntities(Tides.BOSS.get(), WhaleEmpress::isAlive).size() != 1)
                        throw new AssertionError("Expected one new boss");
                    if (!p.level().getEntities(Tides.NPC.get(), DeepseekNpc::isAlive).isEmpty())
                        throw new AssertionError("Victory NPC persisted into rematch");
                });
                next();
            }
            case 21 -> {
                player.connection.sendCommand("tides return");
                next();
            }
            default -> throw new AssertionError(step);
        }
    }

    private static void armour(ServerPlayer p) {
        p.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.DIAMOND_HELMET));
        p.setItemSlot(EquipmentSlot.CHEST, new ItemStack(Items.DIAMOND_CHESTPLATE));
        p.setItemSlot(EquipmentSlot.LEGS, new ItemStack(Items.DIAMOND_LEGGINGS));
        p.setItemSlot(EquipmentSlot.FEET, new ItemStack(Items.DIAMOND_BOOTS));
        p.addEffect(new MobEffectInstance(MobEffects.RESISTANCE, MobEffectInstance.INFINITE_DURATION, 0, false, false, true));
    }

    // Use the music loop wait to take a direct fan hit, then step off a marked row.
    private static void checkRanged(Minecraft mc, WhaleEmpress boss) {
        var server = mc.getSingleplayerServer();
        var id = mc.player.getUUID();
        mc.player.setYRot(180);
        mc.player.setXRot(rangedStage >= 4 ? 11 : 0);
        switch (rangedStage) {
            case 0 -> {
                mc.options.fov().set(72);
                pending = server.submit(() -> {
                    var p = server.getPlayerList().getPlayer(id);
                    var b = p.level().getEntities(Tides.BOSS.get(), WhaleEmpress::isAlive).getFirst();
                    p.teleportTo(p.level(), 8.5, 81, 23.5, Set.of(), 180, 0, true);
                    p.setGameMode(GameType.SURVIVAL);
                    armour(p);
                    p.setInvulnerableTime(0);
                    b.setNoAi(false);
                    b.setTarget(p);
                    b.begin(Move.FAN);
                });
            }
            case 1 -> {
                if (boss.move() != Move.FAN || boss.moveAge() < Move.FAN.hit - 4) return;
                pending = capture(mc, "fan");
            }
            case 2 -> {
                if (boss.move() != Move.FAN || boss.moveAge() < Move.FAN.hit + 5) return;
                pending = capture(mc, "bolts");
            }
            case 3 -> {
                if (mc.player.getHealth() >= 20) return;
                if (boss.move() != Move.FAN || Math.abs(mc.player.getHealth() - 11) > .06F)
                    throw new AssertionError("Expected 25 raw fan damage before resistance and armour");
                pending = server.submit(() -> {
                    var p = server.getPlayerList().getPlayer(id);
                    p.setHealth(20);
                    p.teleportTo(p.level(), 8.5, 81, 23.5, Set.of(), 180, 11, true);
                    var b = p.level().getEntities(Tides.BOSS.get(), WhaleEmpress::isAlive).getFirst();
                    b.setTarget(p);
                    b.begin(Move.RAIN);
                });
            }
            case 4 -> {
                if (boss.move() != Move.RAIN || boss.moveAge() < Move.RAIN.hit - 12) return;
                pending = server.submit(() -> {
                    var p = server.getPlayerList().getPlayer(id);
                    p.teleportTo(p.level(), 8.5, 81, 28.5, Set.of(), 180, 11, true);
                });
            }
            case 5 -> {
                if (boss.move() != Move.RAIN || boss.moveAge() < Move.RAIN.hit - 6) return;
                pending = capture(mc, "rain");
            }
            case 6 -> {
                if (boss.moveAge() < Move.RAIN.hit + 4) return;
                if (mc.player.getHealth() != 20) throw new AssertionError("Rain followed the player after its tell");
                mc.options.fov().set(51);
                pending = server.submit(() -> {
                    var p = server.getPlayerList().getPlayer(id);
                    var b = p.level().getEntities(Tides.BOSS.get(), WhaleEmpress::isAlive).getFirst();
                    b.setNoAi(true);
                    b.practice(3);
                    p.teleportTo(p.level(), 13.5, 81, 25.5, Set.of(), 163.61F, -11, true);
                });
            }
        }
        rangedStage++;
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
