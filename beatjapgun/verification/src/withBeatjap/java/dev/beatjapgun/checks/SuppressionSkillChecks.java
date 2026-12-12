package dev.beatjapgun.checks;

import com.mojang.authlib.GameProfile;
import dev.beatjap.Beatjap;
import dev.beatjap.skill.Skill;
import dev.beatjap.skill.SkillProgress;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.NeoForgeRegistries;
import net.neoforged.neoforge.registries.RegisterEvent;

@EventBusSubscriber(modid = "beatjapgun_checks")
public final class SuppressionSkillChecks {
    private static final DeferredHolder<AttachmentType<?>, AttachmentType<SkillProgress>> PROGRESS =
            DeferredHolder.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, Identifier.parse("beatjap:skills"));

    @SubscribeEvent
    public static void register(RegisterEvent event) {
        event.register(Registries.TEST_FUNCTION, Identifier.parse("beatjapgun_checks:suppression_skill"),
                () -> SuppressionSkillChecks::run);
    }

    private static void run(GameTestHelper test) {
        var level = test.getLevel();
        var gun = new BlockPos(3, 1, 2);
        var stop = gun.east(13).above();
        var station = EmplacementChecks.setup(test, gun, "type92_hmg", 3);
        test.setBlock(stop, Blocks.STONE);
        var aim = Vec3.atCenterOf(test.absolutePos(stop));
        var player = new FakePlayer(level, new GameProfile(UUID.randomUUID(), "suppression"));
        player.snapTo(test.absoluteVec(new Vec3(11.5, 1, 3.5)));
        level.addNewPlayer(player);
        player.setData(PROGRESS, new SkillProgress(SkillProgress.required(4), Map.of(Skill.SUPPRESSION, 4)));
        var helmet = SuppressionChecks.cow(test, new Vec3(7.5, 1.25, 1.5));
        helmet.setItemSlot(EquipmentSlot.HEAD, new ItemStack(BuiltInRegistries.ITEM.getValue(Identifier.parse("beatjap:m35_helmet"))));
        var ally = test.spawnWithNoFreeWill(Beatjap.NATIONALIST_SOLDIER.get(), new Vec3(13.5, 1, 1.5));
        ally.setNoGravity(true);
        test.runAfterDelay(31, () -> {
            var operator = EmplacementChecks.mount(test, gun);
            ally.setOwner(operator.getUUID());
            SuppressionChecks.fire(operator, aim);
        });
        test.runAfterDelay(34, () -> SuppressionChecks.fire(station.operator(), aim));
        test.runAfterDelay(37, () -> SuppressionChecks.fire(station.operator(), aim));
        test.runAfterDelay(38, () -> {
            try {
                test.assertTrue(Skill.SUPPRESSION.active, "The skill page must show suppression as active");
                SuppressionChecks.effects(test, player, 7, 2);
                SuppressionChecks.effects(test, helmet, 110, 0);
                SuppressionChecks.effects(test, ally, 0, 0);
            } finally {
                station.operator().stopRiding();
                level.removePlayerImmediately(player, Entity.RemovalReason.DISCARDED);
            }
            test.succeed();
        });
    }
}
