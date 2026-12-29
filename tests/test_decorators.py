"""Progress decorator tests | 验证装饰器对原有处理函数的影响。"""

import numpy as np
import pytest

from astra.decorators import progress


@pytest.mark.parametrize("by_keyword", [False, True])
def test_processing_preserves_function_behavior(by_keyword, capsys):
    @progress
    def processing(files):
        count, first = len(files), files[0]
        for file in files:
            print(f"Processing {file}")
        return count, first

    files = ["A.fits", "B.fits"]
    result = processing(files=files) if by_keyword else processing(files)
    assert processing.__name__ == "processing"
    assert result == (2, "A.fits")
    output = capsys.readouterr().out
    assert "Processing A.fits" in output
    assert "Processing B.fits" in output
    assert output.count("Process done.") == 1


def test_named_target(capsys):
    @progress(target="files")
    def processing(band, files, *, suffix=".fits"):
        return [f"{band}/{file}{suffix}" for file in files]

    result = processing("J", files=["A", "B"], suffix=".fit")
    assert result == ["J/A.fit", "J/B.fit"]
    assert "Process done." in capsys.readouterr().out


def test_generator_reads_one_frame_at_a_time(capsys):
    processed = []

    def frames():
        for i in range(3):
            # No preloading | 上一帧处理完后才能读取下一帧
            assert len(processed) == i
            yield i

    @progress(total=3)
    def processing(files):
        if not files:
            return
        for file in files:
            processed.append(file)

    processing(frames())
    assert processed == [0, 1, 2]
    assert "Process done." in capsys.readouterr().out


def test_empty_and_early_return(capsys):
    @progress
    def first_file(files):
        for file in files:
            return file
        return None

    assert first_file([]) is None
    assert first_file(["A.fits", "B.fits"]) == "A.fits"
    assert "Process done." not in capsys.readouterr().out


def test_processing_error_propagates(capsys):
    @progress
    def processing(files):
        for file in files:
            raise OSError(file)

    with pytest.raises(OSError, match=r"missing\.fits"):
        processing(["missing.fits"])
    assert "Process done." not in capsys.readouterr().out


def test_method_tracks_frames_and_returns_original_array(capsys):
    class Pipeline:
        @progress
        def subtract_bias(self, frames, bias=1):
            assert frames.shape == (2, 3)
            for i, frame in enumerate(frames):
                frames[i] = frame - bias
            return frames

    frames = np.arange(6).reshape(2, 3)
    result = Pipeline().subtract_bias(frames)
    assert result is frames
    np.testing.assert_array_equal(result, [[-1, 0, 1], [2, 3, 4]])
    assert capsys.readouterr().out.count("Process done.") == 1


def test_unknown_target_rejected_at_decoration():
    with pytest.raises(ValueError, match="images"):
        @progress(target="images")
        def processing(files):
            return list(files)
