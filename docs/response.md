1. One point should be one article. 250-500 words. Similar to the New York Times.

2. Actually, gpt-5 is released, you just don't know about it.For transcription, see transcriptions.md in ./docs . you should use the whisper-1 model

3. they should just be numbered. numbering is fine. metadata about the title of the file/other stuff about the video would be good.

4. no budget constraints for now. you should support passing audio in chunks if the length of the extracted audio from the video is too long. From the documentation in transcriptions.md, I see that 

File uploads are currently limited to 25 MB, and the following input file types are supported: mp3, mp4, mpeg, mpga, m4a, wav, and webm.

5. no, not for now. we can filter out procedural matters in the prompt to specify that we don't care about procedural stuff, but we won't filter it out yet in the actual content/transcribed text that we send to the open ai api.

6. it should continue past partial failures. suggest a reasonable amount of manual intervention.

7. we won't do diarization, but if it is very clear based on context who is speaking, then it's okay to use that in the article. we'll only use english. we just need markdown output

8. no specific samples, i'll just try it out on some videos once the tool is created. no specific metrics for now.

One more thing. Can you move this documentation that you're making actually to the docs folder and then actually in a subfolder in the docs folder, which we can call implementation or something? And then what I want to have in the root folder is just a readme for users on how this works so that when I share it, they'll be able to use it.
