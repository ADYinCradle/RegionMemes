package dev.tides;

import com.mojang.authlib.GameProfile;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.registries.RegisterEvent;

@EventBusSubscriber(modid = Tides.MOD_ID)
public final class DuelChecks {
    @SubscribeEvent
    public static void register(RegisterEvent event) {
        event.register(Registries.TEST_FUNCTION, Identifier.fromNamespaceAndPath(Tides.MOD_ID, "duel"),
                () -> DuelChecks::verify);
    }

    private static FakePlayer fighter(GameTestHelper test, String name) {
        var p = new FakePlayer(test.getLevel(), new GameProfile(UUID.randomUUID(), name));
        p.setGameMode(GameType.SURVIVAL);
        p.setPermanentlyInvulnerable(false);
        p.setInvulnerableTime(0);
        p.connection.markClientLoaded();
        p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.DIAMOND_SWORD));
        p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(Items.SHIELD));
        return p;
    }

    private static void tick(FakePlayer p, Vec3 home, float yaw) {
        // FakePlayer.tick() is empty. Drive the normal player tick exactly once per test tick.
        p.snapTo(home, yaw, 0);
        p.setYHeadRot(yaw);
        p.setDeltaMovement(Vec3.ZERO);
        p.setOnGround(true);
        p.doTick();
    }

    private static final Action[] CHAIN = {
            Action.DODGE, Action.DODGE, Action.DODGE, Action.DODGE, Action.DODGE, Action.DODGE,
            Action.CHARGE, Action.CHARGED,
            Action.LIGHT1, Action.LIGHT2, Action.LIGHT3,
            Action.LIGHT1, Action.LIGHT2, Action.LIGHT3,
            Action.LIGHT1, Action.LIGHT2, Action.LIGHT3
    };

    /** Every queued move must start on the first legal tick with no idle gaps. */
    private static void continuous(GameTestHelper test, FakePlayer p, int elapsed) {
        if (elapsed < 0) return;
        if (elapsed == 0) Combat.input(p, Input.DODGE);
        Combat.State state = Combat.state(p);
        for (int i = 0; i < CHAIN.length; i++) {
            Action expected = CHAIN[i];
            int length = expected == Action.CHARGE ? Combat.CHARGE_TICKS : expected.duration;
            if (elapsed >= length) {
                elapsed -= length;
                continue;
            }
            test.assertTrue(state.action() == expected && state.age(p) == elapsed,
                    "Interrupted move " + (i + 1) + " (" + expected + ") at " + elapsed);
            if (expected == Action.CHARGE) {
                if (elapsed == length - 1) Combat.input(p, Input.RELEASE);
            } else if (elapsed == length - 4 && i + 1 < CHAIN.length) {
                Combat.input(p, switch (CHAIN[i + 1]) {
                    case DODGE -> Input.DODGE;
                    case CHARGE -> Input.HEAVY;
                    default -> Input.LIGHT;
                });
            }
            return;
        }
        test.assertTrue(state.action() == Action.IDLE, "No recovery after final cut");
    }

    private static void verify(GameTestHelper test) {
        var level = test.getLevel();
        TestCourt.prepare(test);
        var dummy = test.spawn(EntityTypes.HUSK, 2, 1, 1);
        dummy.setNoAi(true);
        dummy.getAttribute(Attributes.MAX_HEALTH).setBaseValue(250);
        dummy.getAttribute(Attributes.KNOCKBACK_RESISTANCE).setBaseValue(1);
        dummy.setHealth(250);
        var p = fighter(test, "Duellist");
        var runner = fighter(test, "Runner");
        var home = Vec3.atBottomCenterOf(test.absolutePos(new BlockPos(2, 1, 4)));
        var strike = level.damageSources().mobAttack(dummy);
        var frame = new Object() { int n; float hp; };
        test.onEachTick(() -> {
            tick(p, home, 180);
            tick(runner, home, 0); // Face away from the damage dummy.
            continuous(test, runner, ++frame.n - 10);
            Combat.State s = Combat.state(p);
            switch (frame.n) {
                case 20 -> Combat.input(p, Input.LIGHT);
                case 21 -> {
                    test.assertTrue(s.action() == Action.LIGHT1, "First strike did not start");
                    Combat.input(p, Input.LIGHT);
                }
                case 24 -> test.assertTrue(dummy.getHealth() == 250, "Damage during windup");
                case 25 -> {
                    test.assertTrue(dummy.getHealth() < 245, "Diamond sword did not hit");
                    frame.hp = dummy.getHealth();
                }
                case 29 -> {
                    test.assertTrue(dummy.getHealth() == frame.hp, "Duplicate hit");
                    Combat.input(p, Input.LIGHT);
                }
                case 35 -> test.assertTrue(s.action() == Action.LIGHT2, "Buffered return cut");
                case 43 -> {
                    test.assertTrue(dummy.getHealth() < frame.hp, "Second strike missed");
                    frame.hp = dummy.getHealth();
                    Combat.input(p, Input.LIGHT);
                }
                case 56 -> test.assertTrue(s.action() == Action.LIGHT3 && dummy.getHealth() < frame.hp - 8, "Finisher");
                case 58 -> {
                    Combat.input(p, Input.DODGE);
                    test.assertTrue(Combat.state(p).action() == Action.DODGE && p.getDeltaMovement().z > 1, "Recovery backstep");
                }
                case 60 -> {
                    test.assertFalse(p.hurtServer(level, strike, 8), "Roll did not evade melee");
                    test.assertTrue(p.hurtServer(level, level.damageSources().fall(), 2), "Roll evaded a fall");
                }
                case 65 -> {
                    p.damageCooldownTime = 0;
                    test.assertTrue(p.hurtServer(level, strike, 3), "Protection lasted beyond the sixth tick");
                }
                case 67 -> Combat.input(p, Input.LIGHT);
                case 72 -> test.assertTrue(s.action() == Action.ROLL_CUT, "No roll follow-up");
                case 108 -> {
                    frame.hp = dummy.getHealth();
                    Combat.input(p, Input.HEAVY);
                }
                case 122 -> Combat.input(p, Input.RELEASE);
                case 133 -> test.assertTrue(s.action() == Action.CHARGED && dummy.getHealth() < frame.hp - 13, "Charged strike");
                case 156 -> {
                    frame.hp = dummy.getHealth();
                    test.setBlock(2, 2, 2, Blocks.STONE);
                    Combat.input(p, Input.LIGHT);
                }
                case 166 -> {
                    test.assertTrue(frame.hp == dummy.getHealth(), "Hit through a wall");
                    test.setBlock(2, 2, 2, Blocks.AIR);
                }
                case 181 -> {
                    p.startUsingItem(InteractionHand.OFF_HAND);
                    p.damageCooldownTime = 0;
                    test.assertFalse(p.hurtServer(level, strike, 12), "Early guard");
                    test.assertTrue(Combat.state(p).counter(p), "No riposte window");
                    Combat.input(p, Input.HEAVY);
                }
                case 187 -> test.assertTrue(s.action() == Action.COUNTER && dummy.getHealth() < frame.hp - 10, "Riposte");
                case 239 -> p.startUsingItem(InteractionHand.OFF_HAND);
                case 247, 258, 269, 280 -> {
                    p.damageCooldownTime = 0;
                    p.setHealth(20);
                    int damage = p.getOffhandItem().getDamageValue();
                    p.hurtServer(level, strike, 17);
                    test.assertTrue(p.getHealth() == 20 && p.isBlocking(), "Held guard interrupted");
                    test.assertTrue(p.getOffhandItem().getDamageValue() > damage, "Shield durability was bypassed");
                }
                case 281 -> {
                    test.assertTrue(p.isBlocking() && !p.getCooldowns().isOnCooldown(p.getOffhandItem()), "Shield lockout");
                    Combat.input(p, Input.DODGE);
                    test.assertTrue(Combat.state(p).action() == Action.DODGE && !p.isUsingItem(), "Roll after guarding");
                    dummy.discard();
                    test.succeed();
                }
            }
        });
    }
}
