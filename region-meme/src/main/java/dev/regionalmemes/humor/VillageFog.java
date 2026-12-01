package dev.regionalmemes.humor;

import dev.regionalmemes.RegionalMemes;
import java.util.function.Supplier;
import net.minecraft.core.BlockPos;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.Player;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.attachment.IAttachmentHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

final class VillageFog {
    private record Area(Identifier dimension, BlockPos min, BlockPos max, long until) {
        boolean contains(BlockPos pos) {
            return pos.getX() >= min.getX() && pos.getX() <= max.getX()
                    && pos.getY() >= min.getY() && pos.getY() <= max.getY()
                    && pos.getZ() >= min.getZ() && pos.getZ() <= max.getZ();
        }
    }

    private static final DeferredRegister<AttachmentType<?>> ATTACHMENTS =
            DeferredRegister.create(NeoForgeRegistries.ATTACHMENT_TYPES, RegionalMemes.MOD_ID);
    private static final Supplier<AttachmentType<Area>> FOG = ATTACHMENTS.register("village_fog",
            () -> AttachmentType.builder(() -> new Area(Humor.id("none"), BlockPos.ZERO, BlockPos.ZERO, 0))
                    .sync(StreamCodec.composite(Identifier.STREAM_CODEC, Area::dimension, BlockPos.STREAM_CODEC, Area::min,
                            BlockPos.STREAM_CODEC, Area::max, ByteBufCodecs.VAR_LONG, Area::until, Area::new)).build());

    static void register(IEventBus bus) { ATTACHMENTS.register(bus); }

    static void refresh(Meme.Context context) {
        var bounds = context.village().bounds();
        ((IAttachmentHolder) context.player()).setData(FOG, new Area(context.level().dimension().identifier(),
                new BlockPos(bounds.minX(), bounds.minY() - 2, bounds.minZ()),
                new BlockPos(bounds.maxX(), bounds.maxY() + 8, bounds.maxZ()), context.level().getGameTime() + 40));
    }

    static boolean active(Player player, BlockPos pos) {
        var area = ((IAttachmentHolder) player).getExistingDataOrNull(FOG);
        return area != null && area.until > player.level().getGameTime()
                && area.dimension.equals(player.level().dimension().identifier())
                && area.contains(player.blockPosition()) && area.contains(pos);
    }

    private VillageFog() {}
}
