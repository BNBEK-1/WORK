# Neural networks

## Backpropagation

Backpropagation uses the chain rule to compute the gradient of the loss for every weight,
starting at the output layer.

## Activation functions

ReLU returns zero for negative input and the input itself otherwise.
Sigmoid squeezes values between 0 and 1 and saturates at both ends.

## Vanishing gradients

Gradients shrink as they pass back through many saturating layers, so early layers learn slowly.
Residual connections and ReLU reduce the problem.

## Dropout

Dropout switches off random units during training, so the network can't rely on any one of them.
All units are active at test time.

## Convolutional networks

A convolution slides a small filter over an image and shares its weights across positions.
Pooling reduces the spatial size of feature maps.

## Batch normalization

Batch normalization rescales the activations of a layer using the mean and variance of the mini-batch.
It allows higher learning rates.
